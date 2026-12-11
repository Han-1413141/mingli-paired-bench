"""Derive the public Human Design protocol from the private frozen manifest."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def hash_data(data):
    return hashlib.sha256(data).hexdigest()


def json_hash(obj):
    return hash_data(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode())


def make(folder):
    manifest = (folder/"manifest.json").read_bytes()
    m = json.loads(manifest)
    rows = m["chart_rows"]
    hashes = {}
    precision = Counter()
    for row in rows:
        cid = row["case_id"]
        data = (folder/"participant/packets"/(cid+".json")).read_bytes()
        if hash_data(data) != m["packet_sha256"][cid]:
            raise ValueError(f"Packet changed: {cid}")
        packet = json.loads(data)
        packet.pop("chart")
        hashes[cid] = json_hash(packet)
        precision[packet["birth_time_precision"]] += 1
    scores = json.loads((ROOT/"data/human/item_scores_2015.json").read_bytes())
    champion = next(e for e in scores["entries"] if e["entry_id"] == "2015-R01")
    if champion["unresolved"] or champion["rank"] != 1:
        raise ValueError("Champion response map changed")
    by_item = dict(zip(scores["item_ids"],champion["hits_in_item_order"],strict=True))
    if sum(by_item.values()) != 15 or len(by_item) != 35:
        raise ValueError("Unreviewed 2015 item scores")
    scoring = json.loads((folder/"private/scoring.json").read_bytes())
    stable = [r["case_id"] for r in rows if not r["uncertain_structure"]]
    comparable = [r["case_id"] for r in rows if r["case_id"] in stable and r["year"] in (2011,2015)]
    years = {r["year"]:r for r in m["human_reference"]}
    if any(r["case_id"] not in stable for r in rows if r["year"] == 2011):
        raise ValueError("2011 is not complete in the fixed-structure view")
    stable_2015 = [r["item_id"] for r in scoring if r["case_id"] in stable and r["item_id"] in by_item]
    n15, d15 = sum(by_item[i] for i in stable_2015), len(stable_2015)
    n11, d11 = years[2011]["hits"], years[2011]["questions"]
    return dict(schema="champion-human-design/1",case_count=len(rows),question_count=len(scoring),
                selected_form=m["form"],ordered_item_ids=m["ordered_item_ids"],
                human_baseline_by_year=m["human_reference"],same_form_champion_raw_hits=sum(r["hits"] for r in years.values()),
                human_design_practitioner_same_form_score=None,complete_2012_input_cases=0,
                clock_precision=dict(named_double_hour=precision["原题只记时辰"],reported_whole_hour=precision["原题报整点"]),
                local_manifest_sha256=hash_data(manifest),
                canonical_hash="sha256(utf8(json.dumps(obj, ensure_ascii=False,sort_keys=True,separators=(',',':')))); no trailing newline",
                shared_sha256_by_case=hashes,ordered_shared_hash_sha256=json_hash(list(hashes.items())),
                packet_file_sha256=m["packet_sha256"],method_code_lf_sha256=m["code_sha256"],dependency_versions=m["versions"],
                n_activations=len(rows)*26,fixed_gate_and_line=sum(r["fixed_gate_lines"] for r in rows),
                fixed_gate=sum(r["fixed_gates"] for r in rows),case_stability=rows,
                all_26_activations_fixed_cases=sum(r["fixed_gate_lines"]==26 for r in rows),
                structure_stable_subset=dict(case_ids=stable,items=sum(r["questions"] for r in rows if r["case_id"] in stable),
                    human_hits_on_all_items=None,same_form_comparable_cases=comparable,comparable_2011_complete_form=[n11,d11],
                    comparable_2015_items=[n15,d15],comparable_raw_hits=[n11+n15,d11+d15]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    raw=(json.dumps(make(args.folder),ensure_ascii=False,indent=2)+"\n").encode()
    if args.out.exists():
        if args.out.read_bytes() != raw:
            raise ValueError("Existing public protocol differs")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("xb") as handle:
            handle.write(raw)
    print(hash_data(raw))
