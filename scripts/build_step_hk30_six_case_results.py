"""Hong Kong Step-5/max six-case totals at a fixed time; all inputs are read-only."""
import argparse
import csv
import io
import hashlib
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

from build_system_coverage import ROOT, SOURCES, read, require
from build_system_coverage_snapshot import (BEIJING, STEP, attempt, collect_sources, proof, read_attempts, six_case_sources, when)
from build_step_hk30_common_case import LABELS, SCORE_KEYS, checked, common_request, pack

OUT = SOURCES / "step-hk30-six-case-results.json"
DOC = ROOT / "docs/step-hk30-six-case-results.md"
ITEMS = SOURCES / "step-hk30-six-case-items.csv"
PREVIOUS = SOURCES / "step-hk30-common-case.json"


def makeups(db, base, key, questions, cutoff):
    migration = base / "migration"
    birth = migration / "birth_systems"
    natal = migration / "step-natal-v1/makeup"
    sea = migration / "south-asia/official-step"
    plans = []
    if key == "qizheng":
        home = birth / "step_technical"
        regfile = home / "registration.json"
        reg = read(regfile)
        plans.append((regfile, reg["separate_purpose"], reg["track"], reg["case"], home/"runs"/reg["track"]/reg["case"]))
    elif key in ("western","jyotish"):
        for regfile in [natal/"registration.json", *sorted((natal/"cells").glob("*/registration.json"))]:
            reg = read(regfile)
            if reg["track"] == key:
                case = reg["case"]
                folder = natal/"runs"/key/case if regfile.parent == natal else regfile.parent/"run"
                plans.append((regfile, reg["table"], key, case, folder))
    elif key == "pawukon":
        regfile = sea / "supplement/registration.json"
        plans.append((regfile,read(regfile)["table"],key,"C011",regfile.parent/"runs"/key/"C011"))
    elif key == "mahabote":
        regfile = sea / "stream-makeup/registration.json"
        reg = read(regfile)
        if when(reg["created_utc"]) <= cutoff:
            for case in reg["cases"]:
                plans.append((regfile,reg["table"],key,case,regfile.parent/"runs"/key/case))
    elif key in ("kyusei_kigaku", "modern_ladini"):
        regfile = birth / "step_stream_makeups/registration.json"
        reg = read(regfile)
        if when(reg["created_utc"]) <= cutoff:
            for label in reg["cells"]:
                track,case=label.split("/")
                if track == key:
                    plans.append((regfile,reg["table"],key,case,regfile.parent/"runs"/key/case))
    results = {}
    for regfile, table, track, case, folder in plans:
        require(case not in results, f"补测登记重复 {key} {case}")
        row = next((r for r in read_attempts(db,table,track) if r["case_id"] == case),None)
        rec = attempt(row,STEP,folder,questions[case],cutoff,base) if row else None
        results[case] = {**(rec or {"status":"unsubmitted"}),"registration":proof(regfile,base)}
    return results


def make_snapshot(base, ledger, cutoff):
    migration = base / "migration"
    rootreg = read(migration/"registration.json")
    questions = rootreg["case_questions"]
    reference_questions={c:common_request(read(migration/"step-natal-v1/inputs/bazi"/(c+".json"))) for c in questions}
    keyfile = base/"keys.jsonl"
    sources = {"official_keys":checked(keyfile,rootreg["keys_sha256"],base), "case_map":proof(migration/"registration.json",base)}
    keys = {r["item_id"]:set(r["accepted_answers"]) for r in (json.loads(s) for s in keyfile.read_bytes().splitlines())}
    old = read(PREVIOUS)
    old_rows = {r["key"]:r for r in old["conditions"]}
    cached = {}
    def remember(entry):
        if entry and entry.get("status") == "complete":
            cached[entry["answer"]["sha256"],entry["receipt"]["sha256"]] = {k:entry[k] for k in SCORE_KEYS}
    for r in old_rows.values():
        remember(r["first"])
        remember(r.get("makeup"))
    for group in old["completed_six_case_sets"]:
        for entry in group["cases"].values():
            remember(entry)
    vaults = {}
    for name, folder in [("natal",migration/"step-natal-v1/scores"),("southeast",migration/"south-asia/scores")]:
        for path in sorted(folder.glob("*.json"),reverse=True):
            archive = read(path)
            if when(archive.get("time") or archive["at"]) <= cutoff:
                vaults[name] = archive["rows"]
                sources[name] = proof(path,base)
                break
    cohort_dir = migration/"birth_systems/scores/step_cohorts"
    frozen = cohort_dir/"c9dd638100c2d96fa760.json"
    cohort = read(frozen)["groups"]
    sources["cohorts"] = proof(frozen,base)
    def grade(key,track,case,record,phase):
        answer = record["answer"]
        receipt = record["receipt"]
        pair = answer["sha256"],receipt["sha256"]
        raw = read(base/receipt["path"])
        require(raw["requested_effort"]=="max" and raw["native_model"]==STEP and raw["done"] and raw["finish_reason"]=="stop",
                "回执与 max 配置不一致")
        request=(base/receipt["path"]).with_name("request.json")
        require(hashlib.sha256(request.read_bytes()).hexdigest()==raw["request_sha256"]
                and common_request(read(request)) == reference_questions[case], "共同资料、题面或选项顺序发生变化")
        stage = {"status":"complete","answer":answer,"receipt":receipt,"wire_sha256":raw["request_sha256"]}
        parsed = read(base/answer["path"])
        rows = parsed if isinstance(parsed,list) else parsed["rows"]
        items=[]
        for q,row in zip(questions[case],rows,strict=True):
            selected=row.get("choice")
            hit=(selected in keys[q]) if row["status"]=="answered" else None
            items.append({"item":q,"shown_id":str(row["item_id"]),"status":row["status"],"choice":selected,
                          "correct":hit,"accepted":sorted(keys[q])})
        stage["items"]=items
        item_hits=sum(item["correct"] is True for item in items)
        if pair in cached:
            require(item_hits==cached[pair]["correct"],"逐题记录与既有成绩不符")
            return {**stage, **cached[pair], "score_source":"common_case"}
        valid = sum(r["status"]=="answered" for r in rows)
        abstain = sum(r["status"]=="abstain" for r in rows)
        require(valid+abstain == len(rows) == 5, f"非五题完整终答 {key}/{case}")
        source = None
        if track in cohort:
            c = cohort[track]
            old_score = c.get("technical_makeup") if phase == "makeup" else (c["original_pilot"] if case=="C011" else c["cases"][case])
            if old_score and old_score.get("answer_sha256")==pair[0] and old_score.get("receipt_sha256")==pair[1]:
                hits = old_score["correct"]
                source = "cohorts"
        if not source and phase == "primary":
            for name, archive in vaults.items():
                rows_old = archive.get(key,archive.get("step-5/"+key,{}))
                if all(rows_old.get(q,{}).get("status") in ("answered","abstain") for q in questions[case]):
                    saved = [rows_old[q] for q in questions[case]]
                    require(all(x["status"]==y["status"] and x.get("choice")==y.get("choice")
                                for x,y in zip(rows,saved,strict=True)), "旧评分对应的选择不同")
                    hits = sum(r["correct"] is True for r in saved)
                    source=name
                    break
        if not source:
            hits=item_hits
            source="official_keys"
        require(item_hits==hits, "逐题记录与原评分不符")
        return {**stage, "score_source":source, "answered":valid,"correct":hits,"wrong":valid-hits,"abstain":abstain}

    groups = []
    with sqlite3.connect(ledger.resolve().as_uri()+"?mode=ro",uri=True) as db:
        db.row_factory=sqlite3.Row
        db.execute("BEGIN")
        current_sources = six_case_sources(migration)
        for key, reference in old_rows.items():
            ss = [s for s in current_sources[key] if s[0]==STEP]
            track = ss[0][1]
            done, others = collect_sources(db,ss,questions,cutoff,base)
            original = {r["case"]:grade(key,track,r["case"],r,"primary") for r in done}
            original.update({r["case"]:{k:r[k] for k in ("status","http","evidence")} for r in others})
            original = {c:original.get(c,{"status":"unsubmitted"}) for c in questions}
            second = {}
            for c,rec in makeups(db,base,key,questions,cutoff).items():
                if "answer" in rec:
                    require(original[c]["status"]!="complete", "补测覆盖了已完成首答")
                    got = grade(key,track,c,rec,"makeup")
                    baseline = read(base/original[c]["evidence"]["path"])
                    if "request_sha256" not in baseline:
                        p = (base/original[c]["evidence"]["path"]).parent / "native/receipt.json"
                        baseline=read(p)
                    require(got["wire_sha256"]==baseline["request_sha256"],"补测题面发生变化")
                else:
                    got = {k:rec[k] for k in ("status","http","evidence") if k in rec}
                second[c]={**got,"registration":rec["registration"]}
            union = {case:(row if row["status"]=="complete" else second.get(case,{})) for case,row in original.items()}
            def counts(table):
                selected=[r for r in table.values() if r.get("status")=="complete"]
                return {"cases":len(selected),**{k:sum(r[k] for r in selected) for k in SCORE_KEYS}}
            groups.append({"key":key,"name":reference["name"].removeprefix("香港六例的"),
                           "first":original,"makeups":second,"first_totals":counts(original),"distinct_case_totals":counts(union)})
    return {"schema":"step-hongkong-six-case-results/1","as_of":cutoff.isoformat(),"model":"step-5","effort":"max",
            "case_questions":questions,"common_request_sha256":{c:hashlib.sha256(pack(v)).hexdigest() for c,v in reference_questions.items()},
            "previous_public_score":{"path":"data/sources/"+PREVIOUS.name,
             "sha256":hashlib.sha256(PREVIOUS.read_bytes().replace(b"\r\n",b"\n")).hexdigest()},
            "sources":sources,"groups":groups}
def render(data):
    groups=data["groups"]
    cases=list(data["case_questions"])
    with_chart=[g for g in groups if g["key"]!="no_chart"]
    complete=[g for g in with_chart if g["distinct_case_totals"]["cases"]==6]
    first_complete=sum(g["first_totals"]["cases"]==6 for g in with_chart)
    lines=["# Step-5 在香港六例上的 30 题成绩","",
           f"截至北京时间 {when(data['as_of']).astimezone(BEIJING):%Y-%m-%d %H:%M:%S}，20 种有盘或生日算法的配置中，{first_complete} 种收齐六例首答，另有 {len(complete)-first_complete} 种经单列技术补测收齐 30 题。无盘对照单列。", "",
           "六例均由 Step-5 以最高推理档 max 作答，每例五题。已收齐的答卷经实际请求核对，同一命例在不同配置的共同资料、题干、选项顺序和系统指令一致，变动的是盘面。每道题只有一次计分机会。模型选中认可答案计对，选其他选项计错，明确弃答单列。服务端没有返回完整五题的盘不计分。"
           "[首例 21 组的同题对照](step-hk30-common-case.md) · [各盘收件、评分和技术补测指纹](../data/sources/step-hk30-six-case-results.json)", "",
           "## 已收齐的配置", "",
           "|配置|六盘收件方式|选答|答对 / 30|答错|明确弃答|"+"|".join(cases)+"|",
           "|---|---|---:|---:|---:|---:|"+"---:|"*6]
    def display(g):
        a=g["first"]
        b=g["makeups"]
        scores=g["distinct_case_totals"]
        replacement=[c for c in cases if a[c]["status"]!="complete" and b.get(c,{}).get("status")=="complete"]
        method="六盘首答" if not replacement else "补测 "+ "、".join(replacement)+"，其余首答"
        values=[str((b[c] if c in replacement else a[c])["correct"]) for c in cases]
        return f"|{g['name']}|{method}|{scores['answered']}|{scores['correct']}/30|{scores['wrong']}|{scores['abstain']}|"+ "|".join(values)+"|"
    lines.extend(display(g) for g in complete)
    ctrl=next(g for g in groups if g["key"]=="no_chart")
    if ctrl["distinct_case_totals"]["cases"]==6:
        lines.append(display(ctrl))
    first_only=[g for g in complete if g["first_totals"]["cases"]==6]
    if first_only:
        peak=max(g["first_totals"]["correct"] for g in first_only)
        top="、".join(g["name"] for g in first_only if g["first_totals"]["correct"]==peak)
        lines.extend(["", f"六盘首答均收齐的配置中，{top}答对 {peak}/30。无盘对照逐题明确弃答，共 {ctrl['first_totals']['abstain']} 题。"])
    lines.extend(["","末六列为每例五题中的答对数。经补测收齐的配置保留原始首答，下表列出全部已登记的单盘补测。", "",
                  "## 单独登记的技术补测","",
                  "|配置|命例|首次状态|补测状态|补测选答|补测答对|补测答错|补测弃答|",
                  "|---|---|---|---|---:|---:|---:|---:|"])
    for g in groups:
        for c,r in sorted(g["makeups"].items()):
            labels=[str(r.get(field,"—")) for field in SCORE_KEYS]
            lines.append(f"|{g['name']}|{c}|{LABELS[g['first'][c]['status']]}|{LABELS[r['status']]}|"+ "|".join(labels)+"|")
    lines.extend(["","## 未收齐的配置","",
                  "|配置|原始六盘完整首答|计入已收齐补测后的完整盘数|仍缺哪些盘|","|---|---:|---:|---|"])
    for g in groups:
        n=g["distinct_case_totals"]["cases"]
        if n==6:continue
        missing=[]
        for c,r in g["first"].items():
            if r["status"]!="complete" and g["makeups"].get(c,{}).get("status")!="complete":
                detail=LABELS[r["status"]]
                if c in g["makeups"]: detail += "，补测"+LABELS[g["makeups"][c]["status"]]
                missing.append(f"{c} {detail}")
        lines.append(f"|{g['name']}|{g['first_totals']['cases']}/6|{n}/6|{'。'.join(missing)}|")
    lines.extend(["", "C086 的印度 Lahiri 补测曾收到 HTTP 200，流中断时没有终答。20:28 通过已有响应 ID 回读一次，官方返回 404。藏式组的请求体已经发出，等候响应头时断开，未取得服务端状态或响应 ID。两份原件已保留，现有成绩未增加答卷。[只读回收记录](../data/sources/step-hk30-c086-recovery.json)"])
    lines.extend(["","以上统计只含这六例 30 道原题。85 题、100 题等独立卷另计。运行 `python scripts/build_step_hk30_six_case_results.py --check` 可从公开 JSON 核对本页及[逐题成绩 CSV](../data/sources/step-hk30-six-case-items.csv)。"])
    return "\n".join(lines)+"\n"


def item_csv(data):
    output=io.StringIO(newline="")
    writer=csv.writer(output,lineterminator="\n")
    writer.writerow(["配置","阶段","命例","原题号","卷面题号","收件","作答","所选项","认可答案","逐题结果"])
    for g in data["groups"]:
        for phase,stage in [("首次","first"),("技术补测","makeups")]:
            for case,r in g[stage].items():
                answered={i["item"]:i for i in r.get("items",[])}
                for number,qid in enumerate(data["case_questions"][case],1):
                    item=answered.get(qid)
                    if item:
                        result="答对" if item["correct"] is True else "答错" if item["correct"] is False else "弃答"
                        writer.writerow([g["name"],phase,case,qid,item["shown_id"],LABELS[r["status"]],
                                         "选答" if item["status"]=="answered" else "弃答",item["choice"],
                                         "/".join(item["accepted"]),result])
                    else:
                        writer.writerow([g["name"],phase,case,qid,number,LABELS[r["status"]],"","","","无终答"])
    return output.getvalue()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-root",type=Path)
    parser.add_argument("--ledger",type=Path)
    parser.add_argument("--as-of")
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    flags=[args.local_root,args.ledger,args.as_of]
    require(not any(flags) or all(flags),"本地核验需提供研究目录、只读账本和快照时间")
    if all(flags):
        cutoff=when(args.as_of)
        require(cutoff.microsecond==0 and cutoff<=datetime.now(timezone.utc),"截止时间须为已经过去的整秒")
        snapshot=make_snapshot(args.local_root,args.ledger,cutoff)
    else:
        snapshot=read(OUT)
    require(len(snapshot["groups"])==21 and len(snapshot["case_questions"])==6,"六例或 21 项配置不齐")
    generated={DOC:render(snapshot),ITEMS:item_csv(snapshot)}
    if all(flags):
        generated[OUT]=json.dumps(snapshot,ensure_ascii=False,indent=2)+"\n"
    for path,content in generated.items():
        if args.check:
            require(path.read_text(encoding="utf8")==content,"记录不一致 "+path.name)
        else:
            path.write_text(content,encoding="utf8",newline="\n")
    print(snapshot["as_of"],sum(g["distinct_case_totals"]["cases"]==6 for g in snapshot["groups"]),"complete configurations including control")
if __name__=="__main__":
    main()
