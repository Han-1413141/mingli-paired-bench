"""Offline independent scoring of the five newly registered host makeups."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from compare import HOSTS, check, item_index, lines, read, read_keys, save_csv, save_json, sha

PHASE = "step_host_transport_makeup_v2"
NEW_SLOTS = {("step_code","C023"), ("codex","C022"), ("codex","C031"), ("dsh","C009"), ("dsh","C032")}
DISPLAY = {"Step Code":"step_code","Codex":"codex","DSH":"dsh"}
ORIGINAL_TABLES = {"first.csv":"ab80e47df52eaf3b19dbe1c2e227b7a7664b8ede91cc6ea6ba9f078eae851a90",
                   "supplements.csv":"a67521874c62799bfa81e7fcdadb0331054ca88d255a6e79f371468d11bb39e9"}
ROW_FIELDS = ["case_id","question_id","host","phase","original_status","receipt_status","choice","hit"]


def digest(data):
    return sha256(data).hexdigest()


def sha_file_entry(path, expectation):
    check(path.stat().st_size==expectation["bytes"] and sha(path)==expectation["sha256"],"snapshot file changed")


def first_and_old():
    for filename, expected in ORIGINAL_TABLES.items():
        check(sha(HERE.parent/filename)==expected,"original public score table changed")
    return lines(HERE.parent/"first.csv"), lines(HERE.parent/"supplements.csv")


def summarize(rows):
    return {host:{"answered":sum(r["host"]==host and bool(r["choice"]) for r in rows),
                  "hits":sum(r["host"]==host and r["hit"]=="1" for r in rows)} for host in HOSTS}


def compare_scenarios(first, old, new):
    official_old = [r for r in old if r["phase"]!="service_only"]
    late = [r for r in old if r["phase"]=="service_only"]
    result, comparison = {}, []
    for name, pool in [("first",first),("first_plus_v2",first+new),("first_plus_all_official_makeups",first+official_old+new)]:
        selected={}
        for r in pool:
            if r["choice"]:
                key=(r["host"],r["question_id"])
                check(key not in selected,"two valid answers for same host/item: conflicts require adjudication")
                selected[key]=r
        common=[q for q in sorted({r["question_id"] for r in first}) if all((h,q) in selected for h in HOSTS)]
        pairs=[]
        for q in common:
            row=dict(scenario=name,case_id=selected[HOSTS[0],q]["case_id"],question_id=q)
            for h in HOSTS:
                r=selected[h,q]
                for field in ("phase","choice","hit"):
                    row[h+"_"+field]=r[field]
            pairs.append(row)
        result[name]={"hosts":summarize(selected.values()),"common_questions":len(common),
                      "common_cases":sorted({r["case_id"] for r in pairs}),
                      "common_hits":{h:sum(r[h+"_hit"]=="1" for r in pairs) for h in HOSTS}}
        comparison.extend(pairs)
    result["v2_alone"]={"hosts":summarize(new),"per_case":[{"host":h,"case_id":c,
         "answered":sum(r["host"]==h and r["case_id"]==c and bool(r["choice"]) for r in new),
         "hits":sum(r["host"]==h and r["case_id"]==c and r["hit"]=="1" for r in new)}
         for h,c in sorted(NEW_SLOTS)]}
    result["old_official_makeups_alone"]={"hosts":summarize(official_old),"positions":len(official_old)}
    result["service_only_excluded"]={"hosts":summarize(late),"positions":len(late)}
    return comparison,result


def extract(snapshot,upstream,organizer,out):
    first,old=first_and_old()
    original={(r["host"],r["question_id"]):r for r in first}
    keys,key_shas=read_keys(upstream,item_index(),organizer)
    pins=read(snapshot/"文件指纹.json")
    for name in ("补测封存原件.zip","逐题补测与收件来源.csv","补测收件摘要.json"):
        sha_file_entry(snapshot/name,pins[name])
    package=read(snapshot/"补测收件摘要.json")
    check(package["phase"]==PHASE and package["native_submissions"]==5 and
          package["first_attempt_unchanged"] and package["answered_questions"]==25,"different makeup batch")
    with (snapshot/"逐题补测与收件来源.csv").open(encoding="utf-8-sig",newline="") as f:
        table={(DISPLAY[r["宿主"]],r["题号"]):r for r in csv.DictReader(f)}
    check(len(table)==25,"intake table has missing or duplicate items")
    rows,case_proofs=[],[]
    out.mkdir(parents=True,exist_ok=True)
    finals=out/"finals"
    finals.mkdir(exist_ok=True)
    with zipfile.ZipFile(snapshot/"补测封存原件.zip") as z:
        collection=z.read("blind_intake/collection.json")
        check(digest(collection)==package["collection_sha256"],"collection digest differs")
        records=json.loads(collection)
        check(records["all_terminal"] and records["first_attempts_unchanged"] and records["model"]=="step-5"
              and records["effort"]=="max" and records["phase"]==PHASE,"invalid closed batch")
        check({(r["host"],r["case_id"]) for r in records["cells"]}==NEW_SLOTS and len(records["cells"])==5,"registered cases differ")
        for cell in records["cells"]:
            h,c=cell["host"],cell["case_id"]
            blind=z.read(cell["path"])
            check(digest(blind)==cell["sha256"],"case intake digest differs")
            rec=json.loads(blind)
            check(rec["terminal_status"]=="complete" and (rec["host"],rec["case_id"])==(h,c) and
                  rec["model"]=="step-5" and rec["effort"]=="max" and rec["arm"]=="self_cli","blind intake mismatch")
            paths=[n for n in z.namelist() if n.endswith(f"/{h}/{c}/case/final.json")]
            check(len(paths)==1,"expected one original final")
            wrapper=z.read(paths[0])
            evidence=[e["sha256"] for e in rec["evidence"] if e["path"].replace("\\","/").endswith("/final.json")]
            check(evidence==[digest(wrapper)],"final envelope was not pinned in intake")
            text=json.loads(wrapper)["text"].encode("utf-8")
            # No prose, identifiers, metadata or free-form text allowed in public originals.
            check(re.fullmatch(rb'\{"Q[0-9]{3}":"[A-E]"(?:,"Q[0-9]{3}":"[A-E]"){4}\}',text),"unexpected final text format")
            answers=json.loads(text)
            check(len(answers)==len(rec["rows"])==5,"not a five-question final")
            for r in rec["rows"]:
                q,choice=r["question_id"],r["model_choice"]
                in_table=table[h,q]
                primary=original[h,q]
                check(in_table["盲收原件SHA256"]==cell["sha256"] and in_table["所选字母"]==choice==answers[q]
                      and in_table["盘号"]==primary["case_id"]==c and r["status"]=="answered" and not primary["choice"],
                      "original or makeup choice attribution mismatch")
                rows.append(dict(case_id=c,question_id=q,host=h,phase=PHASE,original_status=primary["receipt_status"],
                                 receipt_status="answered",choice=choice,hit=str(int(choice in keys[q]))))
            file=f"finals/{h}-{c}.json"
            (out/file).write_bytes(text)
            case_proofs.append(dict(host=h,case_id=c,intake_sha256=cell["sha256"],final_container_sha256=digest(wrapper),
                                    public_final=file,source_field="text",public_final_sha256=digest(text)))
    rows.sort(key=lambda r:(r["case_id"],r["question_id"],r["host"]))
    comparison,result=compare_scenarios(first,old,rows)
    save_csv(out/"choices.csv",rows,ROW_FIELDS)
    save_csv(out/"common-items.csv",comparison,list(comparison[0]))
    save_json(out/"scores.json",result)
    save_json(out/"provenance.json",dict(phase=PHASE,model="step-5",effort="max",native_submissions=package["native_submissions"],
        presend_only_local_launches=package["presend_only_local_launches"],source_archive_sha256=pins["补测封存原件.zip"]["sha256"],
        collection_sha256=digest(collection),registration_sha256=package["registration_sha256"],
        item_intake_table_sha256=pins["逐题补测与收件来源.csv"]["sha256"],source_summary_sha256=pins["补测收件摘要.json"]["sha256"],
        original_tables_sha256=ORIGINAL_TABLES,official_files_sha256=key_shas,organizer_keys_sha256=sha(organizer),
        cases=case_proofs,files={n:sha(out/n) for n in ("choices.csv","common-items.csv","scores.json")}))
    verify(out,upstream)


def verify(folder,upstream=None):
    first,old=first_and_old()
    prov=read(folder/"provenance.json")
    for name,value in prov["files"].items():
        check(sha(folder/name)==value,"public comparison file changed")
    rows=lines(folder/"choices.csv")
    check(len(rows)==25 and len({(r["host"],r["question_id"]) for r in rows})==25,"duplicate or missing makeup choice")
    for proof in prov["cases"]:
        path=folder/proof["public_final"]
        check(sha(path)==proof["public_final_sha256"],"public terminal text changed")
        choices={r["question_id"]:r["choice"] for r in rows if (r["host"],r["case_id"])==(proof["host"],proof["case_id"])}
        check(len(choices)==5 and read(path)==choices,"final and item table differ")
    comparison,result=compare_scenarios(first,old,rows)
    check(comparison==lines(folder/"common-items.csv") and result==read(folder/"scores.json"),"merged comparisons differ")
    if upstream:
        keys,_=read_keys(upstream,item_index())
        check(all(r["hit"]==str(int(r["choice"] in keys[r["question_id"]])) for r in rows),"upstream grade differs")
    print("Verified 25 choices, five verbatim final fields, three common-item comparisons and unchanged original tables.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,default=HERE)
    parser.add_argument("--upstream",type=Path)
    parser.add_argument("--snapshot",type=Path)
    parser.add_argument("--organizer-keys",type=Path)
    args=parser.parse_args()
    if args.snapshot:
        if not args.upstream or not args.organizer_keys:
            parser.error("export requires --upstream and --organizer-keys")
        extract(args.snapshot,args.upstream,args.organizer_keys,args.folder)
    else:
        verify(args.folder,args.upstream)


if __name__=="__main__":
    main()

