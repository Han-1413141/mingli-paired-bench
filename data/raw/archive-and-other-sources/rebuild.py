"""Export facts from the frozen v1.1 sitting. Requires the researcher's local source tree."""
from argparse import ArgumentParser
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SOURCES = REPO / "data/sources"
EXAM = Path("thousand-exam-v1.1")
ARCHIVE = Path("archive-integers-v1.1")
OWN = {"ziweicn", "ziweicn-lectures", "iszn-2023-r2", "zhucha-2002-r1", "qianyi-2005"}
EVENT_SOURCE = {
    "completed_age_at_death": "insee",
    "first_elected_lower_house_term_start": "sycomore",
    "election_academie_francaise": "academie-francaise",
    "first_olympic_athletics_start_for_france": "ffa-olympedia",
}
# Education, work and general finance. Other item records contain scoring facts only.
SELECTED_TEXT = set("""
ZW2022-01-Q07 ZW2022-02-Q01 ZW2022-02-Q04 ZW2022-04-Q03 ZW2022-08-Q02
ZW2022-09-Q02 ZW2022-10-Q02 ZW2022-11-Q01 ZW2022-11-Q02 ZW2025-01-Q01 ZW2025-01-Q02
""".split())


def read_json(path):
    return json.loads(path.read_bytes())


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def line_dict(path):
    """Keep the exact JSONL bytes including their line ending for row fingerprints."""
    result = {}
    for line in path.read_bytes().splitlines(keepends=True):
        row = json.loads(line)
        item = row["item_id"]
        if item in result:
            raise ValueError(f"Duplicate row {item} in {path}")
        result[item] = (row, line)
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_lines(path, rows):
    with path.open("wb") as stream:
        for row in rows:
            stream.write((json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode())


def export(local, out):
    out.mkdir(exist_ok=True, parents=True)
    originals = out / "originals"
    originals.mkdir(exist_ok=True)
    inputs = {}
    samples = {}
    protocol = read_json(REPO / "data/protocols/thousand-exam-v1.1.json")

    def record(path, *, url=None, expected=None):
        filename = Path(path).as_posix()
        if filename not in inputs:
            file = local / path
            with file.open("rb") as stream:
                sha = hashlib.file_digest(stream, "sha256").hexdigest()
            inputs[filename] = {"bytes": file.stat().st_size, "sha256": sha}
        row = inputs[filename]
        if expected is not None and row["sha256"] != expected:
            raise ValueError(f"Frozen file differs: {filename}")
        if url:
            row["url"] = url
        return row["sha256"]

    def sample(name, data, **metadata):
        (originals / name).write_bytes(data)
        samples[name] = {"sha256": digest(data), "bytes": len(data), **metadata}

    expected = protocol["archive"]["files_sha256"]
    for name in ["judge/key.jsonl", "judge/evidence.jsonl", "slot-index.jsonl", "participant/no_chart/questions.jsonl"]:
        record(ARCHIVE / name, expected=expected[name])
    record(ARCHIVE / "summary.json", expected=protocol["bundle"]["input_sha256"]["archive"])
    record(EXAM / "participant/questions.jsonl", expected=protocol["bundle"]["form_sha256"])
    for name in ["judge/contest-key.jsonl", "judge/archive-key.jsonl", "slot-index.jsonl"]:
        record(EXAM / name)
    record("catalog/joined-index.json", expected=protocol["bundle"]["input_sha256"]["catalog"])
    catalog = read_json(local / "catalog/joined-index.json")["items"]
    slots = line_dict(local / EXAM / "slot-index.jsonl")
    form_order = {item: pos for pos, item in enumerate(slots, start=1)}
    keys = line_dict(local / ARCHIVE / "judge/key.jsonl")
    exam_keys = line_dict(local / EXAM / "judge/archive-key.jsonl")
    if {i: v[0] for i, v in keys.items()} != {i: v[0] for i, v in exam_keys.items()}:
        raise ValueError("The two sets of archive keys differ")
    if set(keys) != {i for i,(row,_) in slots.items() if row["section"]=="archive"}:
        raise ValueError("Archive slot set differs")
    evidence = line_dict(local / ARCHIVE / "judge/evidence.jsonl")
    archive_slots = line_dict(local / ARCHIVE / "slot-index.jsonl")
    questions = line_dict(local / ARCHIVE / "participant/no_chart/questions.jsonl")
    archive_sources = read_json(SOURCES / "archive-integer-sources.json")
    supplements = read_json(SOURCES / "archive-career-events.json")
    archive_registers = {r["title"]:r for r in read_json(SOURCES / "insee-register-files-202612.json")["resources"]}
    raw_root = Path("migration/global-deceased/sources")
    timed = raw_root / "ogdb-time.csv.zip"
    dump = raw_root / "ogdb-pg-dump.zip"
    for path, field in [(timed, "timed_csv"), (dump, "person_table")]:
        source = archive_sources["timed_birth"][field]
        record(path, url=source["url"], expected=source["sha256"])
    with ZipFile(local / timed) as zipped:
        byte_lines = zipped.read("ogdb-time.csv").splitlines(keepends=True)
    fields = next(csv.reader([byte_lines[0].decode()], delimiter=";"))
    birth_rows = {}
    for raw in byte_lines[1:]:
        entry = dict(zip(fields, next(csv.reader([raw.decode()], delimiter=";")), strict=True))
        if entry["OGID"] in birth_rows:
            raise ValueError("Repeated official OGD ID")
        birth_rows[entry["OGID"]] = (entry, digest(raw))
    with ZipFile(local / dump) as zipped:
        with zipped.open("ogdb-pg-dump") as stream:
            for line in stream:
                if line.startswith(b"COPY public.stats "):
                    stats = bytearray(line)
                    for line in stream:
                        stats.extend(line)
                        if line == b"\\.\n":
                            break
                    break
            else:
                raise ValueError("OGD dataset statistics missing")
    sample("ogd-db-stats.sql", bytes(stats), source=dump.as_posix(), member="ogdb-pg-dump",
           extract="COPY public.stats header through its terminator; original bytes",
           license="CC BY-SA 4.0", attribution="Open Gauquelin Database, Thierry Graff")
    event_death = archive_sources["event_death"]
    for part in ["parquet","opposition"]:
        source = event_death[part]
        record(raw_root / source["local_name"], url=source.get("url", source.get("url_may_change_content")), expected=source["sha256"])
    for name in ["insee-decades.json", "insee-aggregation.json"]:
        path = raw_root / name
        record(path, url=read_json(local / path)["uri"])
    metarow = next(r for r in read_json(local / raw_root / "insee-aggregation.json")["resources"] if r["title"]=="Description des champs")
    schema = (HERE / "originals/insee-description-des-champs.csv").read_bytes()
    if hashlib.sha1(schema).hexdigest() != metarow["checksum"]["value"]:
        raise ValueError("INSEE source schema differs")
    sample("insee-description-des-champs.csv", schema, url=metarow["url"], publisher_sha1=metarow["checksum"]["value"],
           extract="complete source file",license="Licence Ouverte 2.0",attribution="data.gouv.fr, based on Insee registers")
    for name,data in supplements["products"].items():
        record(Path("migration/award-events") / name, expected=data["sha256"])
    record("migration/award-events/ffa-document-lines.private.jsonl", expected=supplements["file_sha256"]["event-sources/ffa-document-lines.private.jsonl"], url=supplements["sources"]["athletics_federation"])
    record("migration/career-events/elected.private.jsonl",expected=archive_sources["event_deputy"]["pool_sha256"])
    record("migration/career-events/elected-sources.private.json",expected=archive_sources["event_deputy"]["source_lock_sha256"])
    rows=[]
    for item,(key,key_line) in keys.items():
        ev,ev_line=evidence[item]
        rec=ev["record"]
        birth,birth_digest=birth_rows[rec["ogid"]]
        if rec["birth_source"] != birth or key["ogd_birth_grade"] != rec["source_grade"]:
            raise ValueError(f"Birth evidence mismatch at {item}")
        event=key["stratum"]
        age=rec.get("event_age",rec.get("age_completed"))
        if type(age) is not int or age != key["answer"] or not ev["clock_validation"]["clock_supported"]:
            raise ValueError(f"Outcome or clock mismatch at {item}")
        row={"item_id":item,"form_position":form_order[item],"form_version":"v1.1","supersedes":archive_slots[item][0]["supersedes"],
             "event":event,"question":questions[item][0]["question"],"observed_age_completed_years":age,
             "ogd_birth_grade":key["ogd_birth_grade"],"ogd_grade_label":protocol["birth_source_grade_labels"][str(key["ogd_birth_grade"])],
             "event_source":EVENT_SOURCE[event],"ogd_csv_row_sha256":birth_digest,
             "research_evidence_row_sha256":digest(ev_line),"research_key_row_sha256":digest(key_line)}
        if "insee" in rec:
            if rec["insee"]["opposition"] is not False:
                raise ValueError(f"Opposition at {item}")
            name="deces-"+rec["insee"]["fichier_origine"]+".txt"
            register=archive_registers[name]
            row.update(register_file=name,register_checksum=register["checksum"])
        else:
            row["event_source_hashes"]={k:rec[k] for k in ["profile_sha256","roster_sha256","discipline_sha256","biography_line_sha256"] if k in rec}
        rows.append(row)
    if len(rows)!=305 or Counter(r["event"] for r in rows) != protocol["archive"]["held_out"]:
        raise ValueError("Archive counts differ")
    write_lines(out / "archive-observations.jsonl", rows)
    sample("archive-research-key-v1.1.jsonl",(local / ARCHIVE / "judge/key.jsonl").read_bytes(),
           source=(ARCHIVE / "judge/key.jsonl").as_posix(),extract="complete original research scoring file; no publisher document")
    contests = line_dict(local / EXAM / "judge/contest-key.jsonl")
    specs={s["namespace"]:s for s in read_json(SOURCES / "catalog-spec.json")["sources"]}
    written=read_json(SOURCES / "ziweicn-lock.json")
    lectures=read_json(SOURCES / "ziweicn-lectures.json")
    rounds={r["case_id"]:r for r in written["rounds"]+lectures["rounds"]}
    taiwan=read_json(SOURCES / "iszn-evidence.json")
    tinfo={r["item_id"]:r for r in taiwan["items"]}
    tav={r["page"]:r for r in taiwan["images"]}
    zh=read_json(SOURCES / "other-contests.json")["zhucha_2002_round1"]
    zhpath="external/other-contests-research/zhucha-176.raw"
    record(zhpath,url=zh["archive_url"],expected=zh["reference_html_sha256"])
    itemfiles={}
    for src in ["ziweicn","ziweicn-lectures","zhucha-2002-r1","qianyi-2005"]:
        path=Path(specs[src]["path"]) / specs[src].get("items","items.jsonl")
        record(path)
        itemfiles[src]=line_dict(local / path)
    local_taiwan_key="external/iszn/bundle/judge/key.json"
    record(local_taiwan_key)
    tkeys=read_json(local/local_taiwan_key)
    for src in ["ziweicn","ziweicn-lectures","zhucha-2002-r1"]:
        record(Path(specs[src]["path"])/"keys.jsonl")
    def school_page(page):
        meta=written["pages"][page]
        local_name="external/"+page+".html"
        record(local_name,url=meta["url"],expected=meta["raw_sha256"])
        return local_name

    school_excerpt_path=school_page("3970")
    school_html=(local / school_excerpt_path).read_bytes()
    anchor=school_html.index("2.命主学历如何？".encode())
    lo=school_html.rindex(b"<p ",0,anchor)
    hi=school_html.index(b"</ol>",anchor)+len(b"</ol>")
    excerpt=school_html[lo:hi]
    if b"<img" in excerpt or b"http" in excerpt or any(x.encode() not in excerpt for x in ["中专","大专","本科"]):
        raise ValueError("Unexpected school excerpt")
    sample("ziweicn-2022-09-q02.htmlfrag",excerpt,source=school_excerpt_path,byte_start=lo,byte_stop_exclusive=hi,
           url=written["pages"]["3970"]["url"],attribution="紫微斗数学堂",license="来源页面的署名转载条件")
    included=[]
    excluded=[]
    for meta in catalog:
        src=meta["source"]
        if src not in OWN:
            continue
        item=meta["id"]
        original=item.split("/item/",1)[1]
        key,line=contests[item] if item in contests else ({},None)
        row={"item_id":item,"source_item_id":original,"source":src,"source_batch_version":specs[src]["batch_version"],
             "case_id":meta["case_id"],"edition":meta["event"],"catalog_status":meta["status"],
             "answer_evidence":specs[src]["answer_evidence"],"form_position":form_order.get(item)}
        if key:
            row.update({k:key[k] for k in ["format","weight","accepted","fields","field_weights"] if k in key})
            row["research_key_row_sha256"]=digest(line)
        if src in {"ziweicn","ziweicn-lectures"}:
            rd=rounds[meta["event"]]
            no=int(original.rsplit("Q",1)[1])
            qidx=rd.get("source_question_numbers",list(range(1,len(rd["option_counts"])+1))).index(no)
            row.update(source_question_no=no, option_count=rd["option_counts"][qidx],
                       question_file=school_page(rd["question_page"]))
            if src=="ziweicn":
                row["answer_file"]=school_page(rd["answer_page"])
            else:
                video=rd["video"]
                row["answer_file"]="external/"+video["cache_filename"]
                record(row["answer_file"],expected=video["sha256"],url=video["url"])
                row["answer_window_seconds"]=rd["answer_windows_seconds"][qidx]
            if original in itemfiles[src]:
                q,qline=itemfiles[src][original]
                row["research_item_row_sha256"]=digest(qline)
                if original in SELECTED_TEXT:
                    raw_page=(local / row["question_file"]).read_bytes()
                    if "转载请注明出处并保留本页链接".encode() not in raw_page:
                        raise ValueError("Missing school reprint notice")
                    row.update(question=q["question"],options=q["options"],attribution="紫微斗数学堂",source_url=q["source_url"])
            else:
                row["reason"]=rd["excluded_questions"][str(no)]
        elif src=="iszn-2023-r2":
            q=tinfo[original]
            img=tav[q["asset"]]
            file=f"external/iszn/p{img['page']:02d}.jpg"
            record(file,url=img["url"],expected=img["sha256"])
            if [tkeys[original]["correct_position"]]!=row["accepted"]:
                raise ValueError("Taiwan original position differs")
            row.update(source_question_no=q["printed_question_no"],option_count=4,question_file=file,answer_file=file,
                       prompt_bbox_px=q["prompt_bbox_px"],key_line_bbox_px=q["key_line_bbox_px"])
        elif src=="zhucha-2002-r1":
            q,qline=itemfiles[src][original]
            row.update(source_question_no=q["question_no"],question_file=zhpath,answer_file=zhpath,
                       research_item_row_sha256=digest(qline))
        else:
            q,qline=itemfiles[src][original]
            row.update(source_question_no=q["question_no"],question_file=school_page("qy1"),answer_file=school_page("qy1"),
                       published_feedback=bool(q["organizer_feedback"]),published_selected_response=bool(q["selected_entry"]),
                       published_points=q["published_points"],research_item_row_sha256=digest(qline),
                       reason="开放题，原页有赛后反馈和入选答卷，未公布逐题数值评分规则。")
        (included if key else excluded).append(row)
    if len(included)!=97 or len(excluded)!=11 or sum("options" in r for r in included)!=len(SELECTED_TEXT):
        raise ValueError("Unexpected contest coverage")
    write_lines(out/"contest-observations.jsonl",sorted(included,key=lambda r:r["form_position"]))
    write_lines(out/"contest-outside-v1.1.jsonl",excluded)
    write_json(out/"source-files.json",{"local_root":"mingli-paired-bench-local","files":dict(sorted(inputs.items()))})
    write_json(out/"originals-manifest.json",samples)


if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--local-root",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    export(args.local_root,args.out)
