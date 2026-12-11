"""Build or verify the blind Step-5 host comparison. All operations are offline."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from hashlib import sha1, sha256
from itertools import combinations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
HOSTS = ("step_code", "codex", "dsh")
YEARS = (2011, 2012, 2015, 2016)
FIELDS = ["case_id", "question_id", "host", "phase", "receipt_status", "choice", "hit"]
TZ = timezone(timedelta(hours=8))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def lines(path):
    return list(csv.DictReader(path.open("r", encoding="utf-8", newline="")))


def save_csv(path, rows, fields):
    with path.open("w",encoding="utf-8",newline="") as fp:
        writer=csv.DictWriter(fp,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def save_json(path,value):
    path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))


def item_index():
    return {r["item_id"]:r for r in map(json.loads,(REPO/"data/indices/items.jsonl").read_bytes().splitlines())
            if r["champion100"]}


def read_keys(upstream, items, registry=None):
    lock=read(REPO/"data/indices/source_lock.json")
    keys={}
    proofs={}
    for year in YEARS:
        name=f"data/hkjfma_{year}.json"
        path=upstream/name
        raw=path.read_bytes()
        check(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==lock["git_blobs"][name],"upstream Git blob changed")
        proofs[name]=sha(path)
        yearly={r["question_no"]:q for q,r in items.items() if r["year"]==year}
        for case in read(path)[1:]:
            for q in case["questions"]:
                qid=yearly[q["question_no"]]
                official=q.get("accepted_answers",[q["answer"]])
                check(qid not in keys and official and set(official)<=set("ABCDE"), "ambiguous item/accepted letter")
                keys[qid]=set(official)
    check(len(keys)==100 and {q for q,x in keys.items() if len(x)>1}=={"Q108"} and keys["Q108"]=={"B","D"},
          "multiple-answer rule changed")
    if registry:
        registered={r["item_id"]:set(r["accepted_answers"]) for r in map(json.loads,registry.read_bytes().splitlines())}
        check(all(registered.get(q)==v for q,v in keys.items()),"independent organizer key and upstream differ")
    return keys,proofs


def compare(rows):
    by_item=defaultdict(dict)
    all_stats={h:dict(planned=0,answered=0,hits=0,status_counts=Counter()) for h in HOSTS}
    for row in rows:
        q,h=row["question_id"],row["host"]
        check(h in HOSTS and h not in by_item[q] and row["phase"]=="first","duplicate primary")
        by_item[q][h]=row
        stats=all_stats[h]
        stats["planned"]+=1
        stats["status_counts"][row["receipt_status"]]+=1
        stats["answered"]+=bool(row["choice"])
        stats["hits"]+=row["hit"]=="1"
    check(len(by_item)==100 and all(set(x)==set(HOSTS) for x in by_item.values()),"primary coverage differs")
    pairs=[]
    for q,answers in sorted(by_item.items()):
        if all(r["choice"] for r in answers.values()):
            values={"case_id":answers[HOSTS[0]]["case_id"],"question_id":q}
            for host in HOSTS:
                values[host+"_choice"]=answers[host]["choice"]
                values[host+"_hit"]=answers[host]["hit"]
            pairs.append(values)
    group={
        "cases":sorted({r["case_id"] for r in pairs}),"questions":len(pairs),
        "hits":{h:sum(r[h+"_hit"]=="1" for r in pairs) for h in HOSTS},
        "three_same_choice":sum(len({r[h+"_choice"] for h in HOSTS})==1 for r in pairs),
        "all_three_correct":sum(all(r[h+"_hit"]=="1" for h in HOSTS) for r in pairs),
        "pairwise":[]}
    for a,b in combinations(HOSTS,2):
        group["pairwise"].append(dict(host_a=a,host_b=b,
          same_choice=sum(r[a+"_choice"]==r[b+"_choice"] for r in pairs),
          both_correct=sum(r[a+"_hit"]==r[b+"_hit"]=="1" for r in pairs),
          a_only_correct=sum(r[a+"_hit"]=="1" and r[b+"_hit"]=="0" for r in pairs),
          b_only_correct=sum(r[a+"_hit"]=="0" and r[b+"_hit"]=="1" for r in pairs),
          both_wrong=sum(r[a+"_hit"]==r[b+"_hit"]=="0" for r in pairs)))
    return pairs, {"first":all_stats,"common_first":group}


def supplement_stats(rows):
    counts=defaultdict(Counter)
    for r in rows:
        c=counts[r["phase"]+"/"+r["host"]]
        c["positions"]+=1
        c["answered"]+=bool(r["choice"])
        c["hits"]+=r["hit"]=="1"
    return dict(sorted(counts.items()))


def direct_collection(blind,upstream,registry,out,as_of):
    index=item_index()
    keys,proofs=read_keys(upstream,index,registry)
    rows,extra,evidence,collections=[],[],[],[]
    def take(path,phase,host,case,expected=None):
        checksum=sha(path)
        check(not expected or expected==checksum,"sealed intake fingerprint mismatch")
        record=read(path)
        check(record["host"]==host and record["case_id"]==case and record["model"]=="step-5" and
              record["effort"]=="max" and record["arm"]=="self_cli","intake belongs to a different condition")
        if phase!="service_only":
            check(record["phase"]==phase,"intake phase mismatch")
        else:
            check(record["stage"]=="provider_final_after_host_exit" and record["host_final_received"] is False,
                  "service reply was not classified as late")
        qids={q for q,i in index.items() if i["case_id"]==case}
        check({r["question_id"] for r in record["rows"]}==qids and len(record["rows"])==5,"incomplete case intake")
        evidence.append({"host":host,"case_id":case,"phase":phase,"intake_sha256":checksum})
        for r in record["rows"]:
            q=r["question_id"]
            letter=r["model_choice"]
            status=r["status"]
            check(status in ("answered","unconfirmed","interrupted","refused","not_submitted","missing_item","invalid","abstained"),
                  "new intake status")
            check((status=="answered" and letter in list("ABCDE"[:index[q]["option_count"]])) or
                  (status!="answered" and letter is None),"invalid choice in intake")
            hit="" if letter is None else str(int(letter in keys[q]))
            (rows if phase=="first" else extra).append(
                dict(case_id=case,question_id=q,host=host,phase=phase,receipt_status=status,choice=letter or "",hit=hit))

    primary_paths=[(host,blind/"first"/host/"collection.json") for host in HOSTS]
    for host,path in primary_paths:
        packet=read(path)
        check(packet["stage"]=="blind_intake_complete" and packet["host"]==host and packet["all_terminal"] and len(packet["cases"])==20,
              "host still has unsealed primary slots")
        collections.append(dict(phase="first",host=host,sha256=sha(path)))
        for cell in packet["cases"]:
            take(path.parent/cell["blind_record_path"],"first",host,cell["case_id"],cell["blind_record_sha256"])
    for phase,name in (("technical_makeup_v1","collection.json"),("technical_presend_recovery_v1","collection_adjudicated.json")):
        path=blind/phase/name
        packet=read(path)
        check(packet["all_terminal"] and packet["phase"]==phase,"incomplete supplementary intake")
        collections.append(dict(phase=phase,sha256=sha(path)))
        for cell in packet["cells"]:
            take(path.parent/cell["blind_record_path"],phase,cell["host"],cell["case_id"],cell["blind_record_sha256"])
    # Select only separately classified late provider finals in the frozen window.
    for p in sorted((blind/"service_only").glob("*/*.json")):
        if p.parent.name in HOSTS and p.stem in {i["case_id"] for i in index.values()} and p.stat().st_mtime<=as_of.timestamp():
            take(p,"service_only",p.parent.name,p.stem)
    first_inputs = {}
    for host in HOSTS:
        p = blind.parent/"first"/host/"C034/case/native/provider_wire/round-001.request.json"
        body = read(p)
        # Store only message roles and tool names, never the content or tool arguments.
        first_inputs[host] = dict(sha256=sha(p),roles=[m["role"] for m in body["messages"]],
                                  tools=[t["function"]["name"] for t in body["tools"]])
    check(len({v["sha256"] for v in first_inputs.values()})==1 and
          all(v["roles"]==["user"] and len(v["tools"])==12 for v in first_inputs.values()),
          "C034 first request differs by host")
    rows.sort(key=lambda r:(r["case_id"],r["question_id"],r["host"]))
    extra.sort(key=lambda r:(r["phase"],r["case_id"],r["question_id"],r["host"]))
    pairs,summary=compare(rows)
    summary.update(model="step-5",effort="max",as_of=as_of.isoformat(),supplements=supplement_stats(extra))
    out.mkdir(parents=True,exist_ok=True)
    save_csv(out/"first.csv",rows,FIELDS)
    save_csv(out/"supplements.csv",extra,FIELDS)
    save_csv(out/"common-first.csv",pairs,["case_id","question_id",*[h+"_"+k for h in HOSTS for k in ("choice","hit")]])
    save_json(out/"summary.json",summary)
    save_json(out/"provenance.json",dict(upstream_commit=read(REPO/"data/indices/source_lock.json")["commit"],
              as_of=as_of.isoformat(),official_files_sha256=proofs,organizer_key_sha256=sha(registry),
              collections=collections,case_intakes=evidence,C034_first_request=first_inputs,files={n:sha(out/n) for n in
              ("first.csv","supplements.csv","common-first.csv","summary.json")}))
    verify(out,upstream)


def verify(folder,upstream=None):
    proof=read(folder/"provenance.json")
    for name,expected in proof["files"].items():
        check(expected==sha(folder/name),f"published file changed: {name}")
    rows=lines(folder/"first.csv")
    extra=lines(folder/"supplements.csv")
    index=item_index()
    item_keys=read_keys(upstream,index)[0] if upstream else None
    seen=set()
    proofs={(v["case_id"],v["phase"],v["host"]) for v in proof["case_intakes"]}
    for r in rows+extra:
        cell=(r["case_id"],r["phase"],r["host"])
        key=cell+(r["question_id"],)
        check(cell in proofs and key not in seen and index[r["question_id"]]["case_id"]==r["case_id"],"invalid provenance or duplicate")
        seen.add(key)
        check((r["hit"] in ["0","1"])==bool(r["choice"]),"missing/answered ambiguity")
        if item_keys and r["choice"]:
            check(bool(int(r["hit"]))==(r["choice"] in item_keys[r["question_id"]]),"upstream score differs")
    paired,summary=compare(rows)
    official=read(folder/"summary.json")
    check(paired==lines(folder/"common-first.csv") and summary["common_first"]==official["common_first"] and
          summary["first"]==official["first"] and supplement_stats(extra)==official["supplements"],"summary or common-case mismatch")
    print(f"Verified {len(rows)} first opportunities, {len(extra)} separate supplementary positions, {len(paired)} common items.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,default=HERE)
    parser.add_argument("--upstream",type=Path,help="BaziQA checkout at the public source lock commit")
    parser.add_argument("--blind-intake",type=Path,help="export from a sealed local first/supplemental intake")
    parser.add_argument("--organizer-keys",type=Path,help="independently frozen organizer keys.jsonl")
    parser.add_argument("--as-of",help="ISO timestamp of the frozen snapshot, including UTC offset")
    args=parser.parse_args()
    if args.blind_intake:
        if not all((args.upstream,args.organizer_keys,args.as_of)):
            parser.error("export requires --upstream, --organizer-keys and --as-of")
        when=datetime.fromisoformat(args.as_of)
        check(when.tzinfo is not None,"specify a timezone")
        direct_collection(args.blind_intake,args.upstream,args.organizer_keys,args.folder,when)
    else:
        verify(args.folder,args.upstream)


if __name__=="__main__":
    main()

