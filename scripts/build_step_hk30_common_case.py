"""Publish the Step-5/max Hong Kong C011 comparison from frozen scoring records."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

from build_system_coverage import ROOT, SOURCES, read, require, public_source_fingerprint
from build_system_coverage_snapshot import (
    BEIJING, STEP, collect_sources, proof, read_attempts, six_case_sources, when,
)

OUTPUT = SOURCES / "step-hk30-common-case.json"
PAGE = ROOT / "docs/step-hk30-common-case.md"
SCORE_KEYS = ("answered", "correct", "wrong", "abstain")
LABELS = {"complete":"已收终答", "interrupted":"流中断", "length":"达到长度上限", "content_filter":"内容过滤",
          "unconfirmed":"提交未确认", "unsubmitted":"已登记未送", "in_progress":"在途",
          "pre_submission_failure":"提交前中断", "provider_failure":"服务端失败"}


def pack(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected, base):
    result = proof(path, base)
    require(result["sha256"] == expected, f"登记指纹不符 {path.name}")
    return result


def common_request(body):
    packet = json.loads(body["messages"][1]["content"])
    packet.pop("chart", None)
    # Keep insertion order of options and displayed questions in the digest.
    fields = dict(packet)
    fields["questions"] = [{**q, "options": list(q["options"].items())} for q in packet["questions"]]
    return {**body, "messages": [body["messages"][0], {**body["messages"][1], "content": fields}]}


def build(args):
    base = args.local_root.resolve()
    migration = base / "migration"
    birth = migration / "birth_systems"
    cutoff = when(args.as_of)
    require(cutoff <= datetime.now(timezone.utc) and cutoff.microsecond == 0, "截止时间须为已经过去的整秒")
    core = read(migration / "registration.json")
    questions = core["case_questions"]
    register = read(SOURCES / "coverage-review-register.json")
    configs = {**register["conditions"], **register["controls"]}
    shared = read(SOURCES / "step-c011-comparison.json")
    named = shared["frozen_inputs_sha256"]
    originals = birth / "scores/C011-step-original-comparison.json"
    southeast = migration / "south-asia/scores/2026-12-11T06-32-40.304985+00-00.json"
    cohorts = birth / "scores/step_cohorts/c9dd638100c2d96fa760.json"
    common_old = read(originals)["groups"]
    sea_old = read(southeast)["rows"]
    new_old = read(cohorts)["groups"]
    key_file = base / "keys.jsonl"
    source_files = {
        "common": checked(originals, named["common_score"], base),
        "southeast": checked(southeast, named["southeast_score"], base),
        "cohorts": proof(cohorts, base),
        "key_register": proof(migration / "registration.json", base),
        "keys": checked(key_file, core["keys_sha256"], base),
    }
    keys = {r["item_id"]: set(r["accepted_answers"]) for r in (json.loads(line) for line in key_file.read_bytes().splitlines())}
    comparison_key_file = base / "natal-migration-v1/private/keys.json"
    source_files["six_case_keys"] = checked(comparison_key_file, read(migration / "step-natal-v1/registration.json")["scoring_keys_sha256"], base)
    require(all(keys[r["item_id"]] == set(r["accepted_answers"]) for r in read(comparison_key_file)),
            "两套已登记评分键在香港卷不一致")
    template = read(migration / "step-natal-v1/inputs/bazi/C011.json")
    expected_common = common_request(template)
    extra_sources = {}
    country_scores = {}
    for group, folder in [("natal", migration / "step-natal-v1/scores"), ("sea", migration / "south-asia/scores")]:
        for path in sorted(folder.glob("*.json"), reverse=True):
            data = read(path)
            stamp = data.get("time") or data.get("at")
            if stamp and when(stamp) <= cutoff:
                country_scores[group] = (path, data)
                break

    def score(key, track, record, old=None, label=None):
        case = record["case"]
        result = {field:record[field] for field in ("answer", "receipt")}
        receipt = read(base / result["receipt"]["path"])
        request = (base / result["receipt"]["path"]).with_name("request.json")
        body = read(request)
        require(receipt["requested_effort"] == body["reasoning_effort"] == "max" and body["model"] == STEP,
                f"推理档位或型号不符 {key}/{case}")
        result.update(request=checked(request, receipt["request_sha256"], base), received_at=receipt["end_utc"])
        parsed = read(base / record["answer"]["path"])
        rows = parsed if isinstance(parsed, list) else parsed["rows"]
        n_abstain = record["abstentions"]
        if old and old.get("received_questions", old.get("received", 0)) == 5:
            require(old["receipt_sha256"] == record["receipt"]["sha256"], f"既有成绩回执不同 {key}/{case}")
            if old.get("answer_sha256"):
                require(old["answer_sha256"] == record["answer"]["sha256"], f"既有成绩答卷不同 {key}/{case}")
            hits = old["correct"]
        else:
            rows_old = None
            if case == "C011" and "step-5/" + key in sea_old:
                label = "southeast"
                rows_old = sea_old["step-5/" + key]
            elif key in ("weton", "pawukon", "mahabote", "western", "jyotish", "bazi", "ziwei", "dangsaju", "maya", "no_chart"):
                collection = "sea" if key in ("weton","pawukon","mahabote") else "natal"
                path, stored = country_scores[collection]
                section = stored["rows"].get("step-5/" + key, stored["rows"].get(key))
                if section and all(section[q]["status"] in ("answered","abstain") for q in questions[case]):
                    label = collection + "_later"
                    extra_sources[label] = proof(path, base)
                    rows_old = section
            if rows_old is not None:
                saved = [rows_old[q] for q in questions[case]]
                require(all(a.get("choice") == b.get("choice") and a["status"] == b["status"]
                            for a,b in zip(rows, saved, strict=True)), "评分记录与终答选择不同")
                hits = sum(r["correct"] is True for r in saved)
            else:
                # Only for answers absent from the frozen score records.
                label = "keys"
                hits = sum(r["status"] == "answered" and r["choice"] in keys[q]
                           for r,q in zip(rows, questions[case], strict=True))
        result.update(status="complete", answered=5-n_abstain, correct=hits, wrong=5-n_abstain-hits,
                      abstain=n_abstain, score_source=label)
        require(min(result[k] for k in SCORE_KEYS) >= 0, "作答计数不符")
        return result

    rows, six_case_results = [], []
    with sqlite3.connect(args.ledger.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        sources = six_case_sources(migration)
        for key, config in configs.items():
            sources_step = [s for s in sources[key] if s[0] == STEP]
            _, track, _, first_root, _, _ = sources_step[0]
            done, other = collect_sources(db, sources_step, questions, cutoff, base)
            finished = {r["case"]:r for r in done}
            attempts = {r["case"]:r for r in other}
            initial = first_root / "C011/native/request.json"
            body = read(initial)
            require(common_request(body) == expected_common and body["model"] == STEP and body["reasoning_effort"] == "max"
                    and "tools" not in body, f"C011 共同展示或参数有差异 {key}")
            if "step-natal-v1" in first_root.parts or "official-step" in first_root.parts:
                regfile = sources_step[0][2]
                reg = read(regfile)
                archived_body = regfile.parent / "inputs" / track / "C011.json"
                expected_sha = reg["body_sha256"][track + "/C011"]
                require(reg["questions"]["C011"] == questions["C011"], f"原题号不一致 {key}")
            else:
                is_extra = "step_methods" in first_root.parts
                regfile = birth / ("step_methods" if is_extra else "step_independent") / "registration.json"
                reg = read(regfile)
                archived_body = (regfile.parent / "requests" if is_extra else birth / "requests/step") / track / "C011.json"
                expected_sha = reg["tracks"][track]["requests"]["C011"]
                require(reg["case_questions"]["C011"] == questions["C011"], f"原题号不一致 {key}")
            require(read(archived_body) == body, f"单盘登记与实际请求有差异 {key}")
            data = dict(key=key, name=config["name"], registration=proof(regfile, base),
                        registered_request=checked(archived_body, expected_sha, base), actual_request=proof(initial, base))
            old_track = new_old.get(track, {})
            if "C011" in finished:
                source = old_track.get("original_pilot") or common_old.get(key)
                data["first"] = score(key, track, finished["C011"], source, "cohorts" if old_track else "common")
            else:
                entry = attempts.get("C011", {"status":"unsubmitted"})
                data["first"] = {k:entry[k] for k in ("status","http","evidence") if k in entry}
            data["six_cases_primary"] = {c:("complete" if c in finished else attempts.get(c,{}).get("status","unsubmitted")) for c in questions}
            data["six_case_evidence"] = {
                case:({"receipt":finished[case]["receipt"], "answer":finished[case]["answer"]}
                      if case in finished else {"evidence":attempts[case]["evidence"]})
                for case in questions if case in finished or case in attempts}
            attempts_to_score = dict(finished)
            if key == "qizheng":
                regfile2 = birth / "step_technical/registration.json"
                reg2 = read(regfile2)
                makeup_root = regfile2.parent / "runs" / track
                tech = [(STEP,track,regfile2,makeup_root,reg2["separate_purpose"],None)]
                accepted, _ = collect_sources(db, tech, {"C011": questions["C011"]}, cutoff, base)
                require(len(accepted) == 1 and reg2["wire_sha256"] == data["actual_request"]["sha256"], "补测登记有误")
                data["makeup_registration"] = proof(regfile2, base)
                data["makeup"] = score(key,track,accepted[0],old_track["technical_makeup"],"cohorts")
                require(data["makeup"]["request"]["sha256"] == data["actual_request"]["sha256"], "补测输入字节改变")
                require("C011" not in attempts_to_score, "首答已完整，无须补测")
                attempts_to_score["C011"] = accepted[0]
            elif key in ("western", "jyotish"):
                reg2 = migration / f"step-natal-v1/makeup/cells/{track}-C011/registration.json"
                info = read(reg2)
                extra = [r for r in read_attempts(db,info["table"],track) if r["case_id"] == "C011"
                         and (r.get("acquired_at") or r.get("submitted"))
                         and when(r.get("acquired_at") or r.get("submitted")) <= cutoff]
                require(not extra, "新技术补测已提交，应另行引入实收记录")
                data["makeup_registration"] = proof(reg2, base)
                data["makeup"] = {"status": "unsubmitted"}
            if set(attempts_to_score) == set(questions):
                cases = {}
                for case in questions:
                    if case == "C011":
                        cases[case] = data.get("makeup") if key == "qizheng" else data["first"]
                    else:
                        cases[case] = score(key,track,attempts_to_score[case],old_track.get("cases",{}).get(case),"cohorts")
                total = {field:sum(r[field] for r in cases.values()) for field in SCORE_KEYS}
                six_case_results.append({"key":key, "makeup_cases":["C011"] if key=="qizheng" else [],
                                         "cases":cases, "total":total})
            rows.append(data)
    source_files.update(extra_sources)
    return {"schema":"step-hk30-common-case/1", "as_of":cutoff.isoformat(), "case":"C011", "model":STEP, "effort":"max",
            "questions":questions["C011"], "six_case_ids":list(questions), "shared_request_sha256": digest(pack(expected_common)),
            "shared_request_rule":"Remove chart from user JSON, preserve displayed question and option order; hash canonical compact UTF-8 JSON.",
            "previous_public_result":{"path":"data/sources/step-c011-comparison.json",
                                      "sha256":public_source_fingerprint(SOURCES / "step-c011-comparison.json")},
            "score_sources":source_files, "conditions":rows, "completed_six_case_sets":six_case_results}

def render(data):
    rows = data["conditions"]
    completed = [r["first"] for r in rows if r["first"]["status"] == "complete"]
    all_abstain = sum(r["abstain"] == 5 for r in completed)
    best = max(r["correct"] for r in completed)
    names = {r["key"]:r["name"].removeprefix("香港六例的") for r in rows}
    top = "、".join(names[r["key"]] for r in rows if r["first"].get("correct") == best)
    snapshot = when(data["as_of"]).astimezone(BEIJING).strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# Step-5 在同一香港命例换盘后的成绩",
        "",
        f"Step-5 在香港赛事命例 C011 作答相同的五道经历题，{top}的首答各对 {best}/5。"
        f"截至北京时间 {snapshot}，20 种有盘或生日算法的条件加 1 种无盘对照，共收齐 {len(completed)} 份首答。"
        f"其中 {all_abstain} 份逐题明确弃答。此处只比较一人的五道题。六例整卷成绩另列在下方。",
        "",
        "21 份请求都指定 `step-5` 和最高推理档 `max`，未启用工具。逐份比较送出的请求，除了盘面，系统指令、参赛年份、出生年份、性别、共同背景、题干和选项顺序均相同。考生看到题号 1 至 5，对应原题 Q045 至 Q049。"
        "[香港六例的选取与试卷](natal-migration.md) · [本页成绩和证据指纹](../data/sources/step-hk30-common-case.json)",
        "",
        "## C011 的首次作答", "",
        "“选答”是模型选了具体选项的题数。“全弃答”表示收齐五题且五题均明确弃答。未收到终答时，选答、对错和弃答均记为“—”。末列是同一配置在香港六例已收齐的首答盘数。",
        "",
        "|配置|C011 首次作答|选答|答对|答错|弃答|六例首答收齐|",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        first = row["first"]
        state = "全弃答" if first.get("abstain") == 5 else LABELS[first["status"]]
        cells = [str(first.get(field, "—")) for field in SCORE_KEYS]
        complete_cases = sum(v == "complete" for v in row["six_cases_primary"].values())
        lines.append(f"|{names[row['key']]}|{state}|" + "|".join(cells) + f"|{complete_cases}/6|")
    lines.extend(["", "西洋整宫盘、印度 Lahiri 本命盘和七政四余的 C011 首次提交后均发生流中断。巴厘 Pawukon 的 C011 有传输尝试记录，未取得服务端回执。西洋整宫盘另一次达到长度上限发生在 C092，未归入 C011。", "",
                  "## C011 的技术补测", "",
                  "|配置|补测状态|选答|答对|答错|弃答|", "|---|---|---:|---:|---:|---:|"])
    for row in rows:
        if "makeup" not in row:
            continue
        result = row["makeup"]
        cells = [str(result.get(field,"—")) for field in SCORE_KEYS]
        lines.append(f"|{names[row['key']]}|{LABELS[result['status']]}|" + "|".join(cells) + "|")
    lines.extend(["","七政四余 C011 的补测使用与首次提交完全相同的请求字节，有独立登记、原生完成回执和五题终答。西洋和印度本命盘的补测已有单盘登记，快照时尚未发送。","","## 香港六例共 30 题",""])
    for group in data["completed_six_case_sets"]:
        name = names[group["key"]]
        substitute = group["makeup_cases"]
        if substitute:
            primary = [r for c,r in group["cases"].items() if c not in substitute]
            first_correct = sum(r["correct"] for r in primary)
            total = group["total"]
            lines.append(f"**{name}** 的首轮共登记 30 题，收到 {5*len(primary)} 道终答，其中 {first_correct} 对、{sum(r['wrong'] for r in primary)} 错。C011 的五题首轮缺失。单列的 C011 补测答对 {group['cases']['C011']['correct']}/5。取该补测和其余五例首答，每道原题只计一次，六例合计 **{total['correct']}/30**，{total['wrong']} 错、{total['abstain']} 弃答。")
        else:
            lines.append(f"**{name}** 收齐全部六例首答，合计 **{group['total']['correct']}/30**，{group['total']['wrong']} 错、{group['total']['abstain']} 弃答。")
        lines.extend(["", "|命例|" + "|".join(group["cases"]) + "|",
                      "|---|" + "---:|"*len(group["cases"]),
                      "|答对数|" + "|".join(f"{r['correct']}/5" + ("（补测）" if c in substitute else "") for c,r in group["cases"].items()) + "|", ""])
    lines.extend(["其余配置仍有缺盘，首答收件数见上表，未列整卷分数。85 题和 100 题冠军同题卷另行统计。", "",
                  "本页沿用原有逐盘成绩。评分记录尚未收录的终答才按冻结的原题答案计分。公开 JSON 保存题号、请求与回执指纹、评分来源和计数。运行 `python scripts/build_step_hk30_common_case.py --check` 可用 JSON 核对本页。"])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-root", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--as-of", help="含时区的截止时间")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    flags = [args.local_root, args.ledger, args.as_of]
    require(not any(flags) or all(flags), "核对原件时须同时提供研究目录、只读账本和截止时点")
    snapshot = build(args) if all(flags) else read(OUTPUT)
    require(len(snapshot["conditions"]) == 21 and snapshot["questions"] == [f"Q{i:03}" for i in range(45,50)], "C011 的条件或题目不齐")
    generated = {PAGE:render(snapshot)}
    if all(flags):
        generated[OUTPUT] = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
    for path, content in generated.items():
        if args.check:
            require(content == path.read_text(encoding="utf8"), f"内容与证据不一致 {path.name}")
        else:
            path.write_text(content, encoding="utf8", newline="\n")
    print(f"{snapshot['as_of']} | {len(snapshot['conditions'])} configurations | {len(snapshot['completed_six_case_sets'])} six-case sets")


if __name__ == "__main__":
    main()
