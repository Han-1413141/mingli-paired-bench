"""Build public track lists or install them alongside a local reconstruction."""
import argparse
import json
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

def catalog(data):
    items = {r["item_id"]:r for r in (json.loads(line) for line in
             (data / "indices/items.jsonl").read_text(encoding="utf-8").splitlines())}
    subsets = read(data / "indices/subsets.json")
    human = read(data / "human/direct_sets.json")["sets"]
    known = set(subsets["paired_strict"])
    tracks = {}
    def add(name, ids, methods, hits, rule, basis, human_rows=None):
        ids = sorted(ids)
        if len(set(ids)) != len(ids) or any(q not in items for q in ids):
            raise ValueError("Invalid or duplicate source join")
        tracks[name] = dict(item_ids=ids, questions=len(ids), cases=len({items[q]["case_id"] for q in ids}),
                            human_hits=hits, human_denominator=len(ids), input_methods=methods,
                            chart_policy=rule, human_basis=basis, years=sorted({items[q]["year"] for q in ids}),
                            human_rows=human_rows or [])
    for method in ("bazi", "ziwei"):
        block = human[method]
        ids = block["item_ids"]
        assert all(items[q]["origin_method"] == method for q in ids)
        assert sum(row["questions"] for row in block["by_year"]) == len(ids)
        add("human_native_" + method,ids,[method],block["reference_hits"],"source_civil_clock",
            "direct scores for the exact contest groups; the competitor's actual method is unknown",
            [{k:r[k] for k in ("year","reference_entry_id","reference_hits","questions","official_groups")} for r in block["by_year"]])
    main = subsets["champion100"]
    for name, ids, expected, rule in (
        ("human_paired100",main, (100,54),"source_civil_clock"),
        ("human_paired_strict85",[q for q in main if q in known],(85,46),"strict_eligible")):
        years = {items[q]["year"] for q in ids}
        if any({q for q,r in items.items() if r["year"]==y} - set(ids) for y in years):
            raise ValueError("A partial year cannot use a whole-year champion score")
        by_year = {2011:(8,15),2012:(8,15),2015:(15,35),2016:(23,35)}
        rows = [dict(year=y,hits=by_year[y][0],questions=by_year[y][1]) for y in sorted(years)]
        total=sum(r["hits"] for r in rows)
        assert (len(ids),total)==expected
        add(name,ids,["bazi","ziwei"],total,rule,"sum of the original champion raw scores on four or three complete annual editions",rows)
    return dict(schema="mingli-paired-tracks/1", source_reference="data/human",tracks=tracks)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir",type=Path,default=Path("data"))
    parser.add_argument("--write-public",type=Path,help="Write the public factual track catalog")
    parser.add_argument("--install",type=Path,help="Install the track IDs into a local materialized data directory")
    args=parser.parse_args()
    output=catalog(args.data_dir)
    if args.write_public:
        save(args.write_public,output)
    if args.install:
        if read(args.install/"summary.json")["source_commit"] != read(args.data_dir/"indices/source_lock.json")["commit"]:
            raise ValueError("The local data and the public track catalog have different source revisions")
        local=args.install/"subsets.json"
        subsets=read(local)
        allowed=set(subsets["all555"])
        for name,track in output["tracks"].items():
            if not set(track["item_ids"]) <= allowed:
                raise ValueError("Local reconstruction has different item IDs")
            if name in subsets and subsets[name]!=track["item_ids"]:
                raise ValueError(f"Conflicting existing local track {name}")
            subsets[name]=track["item_ids"]
        temp=local.with_name("subsets.install.tmp")
        save(temp,subsets)
        temp.replace(local)
        save(args.install/"track_references.json",output)
    for name,track in output["tracks"].items():
        print(f"{name}: {track['cases']} cases, {track['questions']} items, human {track['human_hits']}/{track['human_denominator']}")

if __name__=="__main__":
    main()