"""Read registered local runs at one cutoff and update the public coverage register.

No inference, network requests or billing updates are made. This collector reads
only allowlisted registration tables, in a read-only SQLite transaction.
"""
import argparse
import hashlib
import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from build_system_coverage import REGISTER, read, require

STEP = "step-5"
ASTRA = "gpt-6.2-astra"
BEIJING = timezone(timedelta(hours=8))


def proof(path, base, prefix=None):
    data = path.read_bytes() if prefix is None else prefix
    result = {"path": path.relative_to(base).as_posix(), "sha256": hashlib.sha256(data).hexdigest()}
    if prefix is not None:
        result["prefix_bytes"] = len(data)
    return result


def when(value):
    timestamp = datetime.fromisoformat(value)
    require(timestamp.tzinfo is not None, "时间缺少时区")
    return timestamp


def six_case_sources(migration):
    birth = migration / "birth_systems"
    sources = {}

    def bind(key, model, track, reg, folder, provider=None):
        config = read(reg)
        sources.setdefault(key, []).append((model, track, reg, folder, config.get("table") or config["paid_table"], provider))

    for key in ["bazi", "ziwei", "western", "jyotish", "dangsaju", "maya", "no_chart"]:
        home = {"dangsaju": migration / "calendar/dangsaju", "maya": migration / "maya/official"}.get(key, migration)
        bind(key, ASTRA, key, home / "registration.json", home / "runs" / key if home == migration else home / "runs")
        home = migration / "step-natal-v1"
        bind(key, STEP, key, home / "registration.json", home / "runs" / key)
    for key in ["weton", "pawukon", "mahabote"]:
        home = migration / "south-asia/official-astra" / key
        bind(key, ASTRA, key, home / "registration.json", home / "runs")
        home = migration / "south-asia/official-step"
        bind(key, STEP, key, home / "registration.json", home / "runs" / key)
    for key, track in {"qizheng": "qizheng_moira", "human_design": "human_design",
                       "paulus-seven-lots": "paulus_seven_lots", "biruni-firdaria": "biruni_firdaria",
                       "kyusei_kigaku": "kyusei_kigaku", "sukuyo_honmei": "sukuyo_honmei"}.items():
        for provider, model in [("astra", ASTRA), ("step", STEP)]:
            bind(key, model, track, birth / "registration.json", birth / "runs" / provider / track, provider)
        home = birth / "step_independent"
        bind(key, STEP, track, home / "registration.json", home / "runs" / track)
    for key, track in {"modern_life_path": "modern_life_path", "modern_cardology": "modern_cardology",
                       "modern_ladini": "modern_ladini", "tibetan_mewa": "tibetan_phugpa_mewa",
                       "vimshottari": "jyotish_vimshottari"}.items():
        home = birth / "step_methods"
        bind(key, STEP, track, home / "registration.json", home / "runs" / track)
    return sources


def read_attempts(db, table, track, provider=None):
    require(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table), "登记表名无效")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
        return []
    filters = {"track": track}
    if provider:
        filters["provider"] = provider
    query = f'SELECT * FROM "{table}" WHERE ' + " AND ".join(f"{key}=?" for key in filters) + " ORDER BY case_id"
    return [dict(row) for row in db.execute(query, list(filters.values()))]


def completion(folder, receipt, model, expected):
    raw = read(receipt)
    answer = folder / "answer.json"
    result = read(answer)
    rows = result if isinstance(result, list) else result["rows"]
    require(raw["status"] == "completed" and raw.get("http", raw.get("http_status")) == 200 and raw.get("response_id"),
            f"缺少完成回执 {folder}")
    require((raw.get("native_model") or raw.get("origin")) == model, f"返回型号不符 {folder}")
    if model == STEP:
        require(raw.get("done") is True and raw.get("finish_reason") == "stop", f"未收到正常结束标记 {folder}")
        require(hashlib.sha256((folder / "native/answer.txt").read_bytes()).hexdigest() == raw["answer_sha256"],
                f"原生终答指纹不符 {folder}")
    if isinstance(result, dict):
        require(result["status"] == "completed" and result["response_id"] == raw["response_id"] and
                result["request_sha"] == raw.get("request_sha", raw.get("request_sha256")), f"答卷与回执不配对 {folder}")
    identifiers = {str(row["item_id"]) for row in rows}
    require(len(rows) == len(expected) == len(identifiers) and identifiers in
            (set(expected), {str(n) for n in range(1, len(expected) + 1)}), f"答卷题号不齐 {folder}")
    for row in rows:
        require(row["status"] == "abstain" or (row["status"] == "answered" and row["choice"] in ["A","B","C","D"]),
                f"未识别的正式终答 {folder}")
    if model == STEP:
        # The adapter preserves the model's item IDs in these response maps.
        native = json.loads((folder / "native/answer.txt").read_bytes())
        normalized = {str(row["item_id"]): row.get("choice", "X") for row in rows}
        require(native == normalized, f"逐题答案与原生文本不符 {folder}")
    return answer, sum(row["status"] == "abstain" for row in rows)


def attempt(row, model, folder, expected, cutoff, base):
    started = row.get("submitted") or row.get("acquired_at")
    if not started or when(started) > cutoff or row["status"] in ("reserved", "never_sent"):
        return None
    record = {"model": model, "case": row["case_id"]}
    receipt = folder / ("native/receipt.json" if model == STEP else "r1-01.receipt.json")
    raw = read(receipt) if receipt.is_file() else {}
    finished = raw.get("end_utc") or raw.get("ended")
    if finished and when(finished) <= cutoff:
        http = raw.get("http", raw.get("http_status"))
        if raw["status"] == "completed":
            answer, abstentions = completion(folder, receipt, model, expected)
            return {**record, "answer": proof(answer, base), "receipt": proof(receipt, base), "abstentions": abstentions}
        pre = folder / "pre_submission_evidence.json"
        if pre.is_file() and when(read(pre)["at"]) <= cutoff and read(pre)["provider_http_requests"] == 0:
            return {**record, "status": "pre_submission_failure", "http": None, "evidence": proof(pre, base)}
        reason = raw.get("finish_reason")
        if reason in ("length", "content_filter"):
            status = reason
        elif raw.get("status") == "native_failed" and http:
            status = "provider_failure"
        else:
            status = "interrupted" if http else "unconfirmed"
        return {**record, "status": status, "http": http, "evidence": proof(receipt, base)}
    # Save the byte length of the first provider header record. Subsequent
    # log appends cannot change this timestamped evidence of receipt.
    provider_log = folder / "native/provider.jsonl"
    if provider_log.is_file():
        prefix = b""
        with provider_log.open("rb") as stream:
            for line in stream:
                if not line.endswith(b"\n"):
                    break
                event = json.loads(line)
                prefix += line
                if event.get("event") == "upstream" and when(event["at"]) <= cutoff:
                    return {**record, "status": "in_progress", "http": event["http_status"],
                            "evidence": proof(provider_log, base, prefix)}
    http_file = folder / "r1-01.http.json"
    if http_file.exists() and when(read(http_file)["at"]) <= cutoff:
        return {**record, "status": "in_progress", "http": read(http_file)["http"], "evidence": proof(http_file, base)}
    # A worker ticket identifies the attempt, but does not establish delivery.
    return {**record, "status": "unconfirmed", "http": None, "evidence": proof(folder / "ticket.json", base)}


def collect_sources(db, sources, questions, cutoff, base):
    completed, other = [], []
    seen = set()
    for model, track, _, root, table, provider in sources:
        for row in read_attempts(db, table, track, provider):
            case = row["case_id"]
            if case not in questions:
                continue
            record = attempt(row, model, root / case, questions[case], cutoff, base)
            if record is None:
                continue
            key = model, case
            require(key not in seen, f"同盘出现重复首答 {key}")
            seen.add(key)
            (completed if "answer" in record else other).append(record)
    return completed, other


def collect(register, db, base, cutoff):
    migration = base / "migration"
    birth = migration / "birth_systems"
    core = read(migration / "registration.json")
    configurations = {**register["conditions"], **register["controls"]}
    sources = six_case_sources(migration)
    require(set(configurations) == set(sources), "登记与运行目录不一致")
    for key, runs in sources.items():
        condition = configurations[key]
        completed, other = collect_sources(db, runs, core["case_questions"], cutoff, base)
        condition["completed_cases"] = completed
        condition["execution"] = {
            "planned_models": sorted({source[0] for source in runs}),
            "planned_cases": core["case_ids"],
            "registration_proofs": [proof(path, base) for path in dict.fromkeys(source[2] for source in runs)],
            "other_attempts": other,
        }
        if completed:
            condition["status"] = "received"
            condition["proofs"].update({key: completed[0][key] for key in ("answer", "receipt")})
        elif any(entry["status"] in ("interrupted", "provider_failure", "content_filter", "length") for entry in other):
            condition["status"] = "technical"
        elif other:
            condition["status"] = "running" if any(entry["status"] == "in_progress" for entry in other) else "attempted"
    register["receipt_snapshot_iso"] = cutoff.astimezone(BEIJING).isoformat()
    register["receipt_snapshot"] = cutoff.astimezone(BEIJING).strftime("%Y-%m-%d %H:%M:%S（北京时间）")
    tech = birth / "step_technical"
    reg = tech / "registration.json"
    spec = read(reg)
    records = [(STEP, spec["track"], reg, tech / "runs" / spec["track"], spec["separate_purpose"], None)]
    done, other = collect_sources(db, records, {spec["case"]: core["case_questions"][spec["case"]]}, cutoff, base)
    register["separate_makeup"] = {"track": "qizheng", "case": spec["case"], "planned": 1,
                                   "submitted": len(done) + sum(a["status"] not in ("unconfirmed", "pre_submission_failure") for a in other),
                                   "completed_cases": done, "other_attempts": other, "proof": proof(reg, base)}
    register["separate_suites"] = {}
    for suite in ["birth85", "birth85_followup", "date100"]:
        home = birth / "champion_suites" / suite
        reg = home / "registration.json"
        spec = read(reg)
        if when(spec["effect_utc"]) > cutoff:
            continue
        require(set(spec["cases"]).isdisjoint(core["case_ids"]), "独立卷与香港六例混入同一盘")
        tracks = {}
        for track in spec["tracks"]:
            records = [(STEP, track, reg, home / "runs" / track, spec["table"], None)]
            done, other = collect_sources(db, records, spec["case_questions"], cutoff, base)
            tracks[track] = {"completed_cases": done, "other_attempts": other}
        register["separate_suites"][suite] = {"proof": proof(reg, base), "tracks": tracks}
    conditions = register["conditions"]
    for key in ["maya", "weton"]:
        conditions[key].pop("note", None)
    conditions["pawukon"]["note"] = "Step-5 的 C011 留有传输尝试记录，未取得服务端回执。"
    conditions["qizheng"]["note"] = "每盘含十一曜，六盘的 66 个宿名经独立复核全部一致。C011 首次提交后流中断，另行登记的补测见表下。"
    for key in ["paulus-seven-lots", "biruni-firdaria"]:
        conditions[key]["note"] = "另制 305 个档案例。"
    for key in ["modern_life_path", "modern_cardology", "modern_ladini"]:
        conditions[key]["note"] = "档案卷另有 305 道原题。"
    return register


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-root", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--as-of", required=True, help="有时区的 ISO 8601 截止时间，精确到秒")
    parser.add_argument("--check", action="store_true", help="只比对登记，不写入文件")
    args = parser.parse_args()
    cutoff = when(args.as_of)
    require(cutoff.microsecond == 0 and cutoff <= datetime.now(timezone.utc), "截止时间须为过去或当前的整秒")
    with sqlite3.connect(args.ledger.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        snapshot = collect(read(REGISTER), db, args.local_root.resolve(), cutoff)
    content = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        require(REGISTER.read_text(encoding="utf-8") == content, "本地记录与快照不符")
    else:
        REGISTER.write_text(content, encoding="utf-8", newline="\n")
    print(snapshot["receipt_snapshot"])


if __name__ == "__main__":
    main()
