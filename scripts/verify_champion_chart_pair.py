"""Verify both 85-question forms offline and produce a private handoff for the receiver."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "data/protocols/champion-human-design.json"
PUBLIC_KEYS = {"reference_year","birth_calendar_year","gender","birth_time_precision","shared_context","questions"}
TRACKS = ("human_design", "qizheng_moira_range")


def digest(data):
    return sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def verify(local, out):
    spec = json.loads(PROTOCOL.read_bytes())
    human = local/"champion-human-design-v1"
    seven = local/"champion-qizheng-v1"
    source = local/"release-v0.1.0/human_paired_strict85-bazi"
    human_manifest = (human/"manifest.json").read_bytes()
    if digest(human_manifest) != spec["local_manifest_sha256"]:
        raise ValueError("Human Design source registration differs")
    qizheng_bytes = (seven/"manifest.json").read_bytes()
    qizheng = json.loads(qizheng_bytes)
    if (qizheng["track"] != TRACKS[1] or qizheng["shared_human_design_manifest_sha256"] != digest(human_manifest)
            or qizheng["reference"] != spec["human_baseline_by_year"] or qizheng["ordered_item_ids"] != spec["ordered_item_ids"]):
        raise ValueError("Qizheng registration differs")
    key_hash = digest((human/"private/scoring.json").read_bytes())
    if key_hash != qizheng["scoring_file_sha256"] or key_hash != digest((seven/"private/scoring.json").read_bytes()):
        raise ValueError("Organizer scoring maps differ")
    source_manifest = json.loads((source/"form.json").read_bytes())
    if digest((source/"form.json").read_bytes()) != json.loads(human_manifest)["parent_form_sha256"]:
        raise ValueError("Contest source registration differs")
    original = source_manifest["items"]
    ordered = spec["ordered_item_ids"]
    if ordered != [r["item_id"] for r in original]:
        raise ValueError("Contest item order differs")
    rows = []
    for cid in dict.fromkeys(r["case_id"] for r in original):
        first = None
        files = {}
        for track, folder in zip(TRACKS, (human,seven)):
            path = folder/"participant/packets"/f"{cid}.json"
            data = path.read_bytes()
            obj = json.loads(data)
            if set(obj) != PUBLIC_KEYS | {"chart"} or not obj.pop("chart"):
                raise ValueError(f"Unexpected visible fields or missing chart for {cid} {track}")
            if first is not None and canonical(obj) != canonical(first):
                raise ValueError(f"Shared fields differ for {cid}")
            if any(set(q) != {"item_id","question","options"} for q in obj["questions"]):
                raise ValueError("Unexpected visible question field")
            first = obj
            files[track] = dict(relative_path=path.relative_to(local).as_posix(),sha256=digest(data))
        common = digest(canonical(first))
        if common != spec["shared_sha256_by_case"][cid]:
            raise ValueError(f"Shared content differs from registered human form: {cid}")
        if files[TRACKS[0]]["sha256"] != spec["packet_file_sha256"][cid]:
            raise ValueError("Human Design chart changed")
        if files[TRACKS[1]]["sha256"] != qizheng["packet_sha256"][cid] or common != qizheng["shared_only_sha256"][cid]:
            raise ValueError("Qizheng chart or shared data changed")
        frozen = json.loads((source/"packets"/f"{cid}.json").read_bytes())
        if digest(canonical(frozen)) != source_manifest["packet_sha256"][cid]:
            raise ValueError("Source questions changed")
        ids = [r["item_id"] for r in original if r["case_id"] == cid]
        if ids != [q["item_id"] for q in frozen["questions"]]:
            raise ValueError("Case item mapping differs")
        for i,(a,b) in enumerate(zip(frozen["questions"],first["questions"],strict=True),1):
            if a["question"] != b["question"] or list(a["options"].items()) != list(b["options"].items()) or b["item_id"] != str(i):
                raise ValueError("Contest question/order mismatch")
        if first["shared_context"] != frozen.get("shared_context",[]) or first["reference_year"] != frozen["reference_year"]:
            raise ValueError("Contest common facts differ")
        rows.append(dict(case_id=cid,year=first["reference_year"],source_item_ids=ids,
                         ordered_options=[list(q["options"]) for q in first["questions"]],
                         common_sha256=common,packets=files))
    pairs = [[r["case_id"],r["common_sha256"]] for r in rows]
    whole = digest(canonical(pairs))
    if whole != spec["ordered_shared_hash_sha256"] or len(rows) != 17 or sum(len(r["source_item_ids"]) for r in rows) != 85:
        raise ValueError("Incomplete common set")
    data = dict(schema="champion-hd-qizheng-handoff/1",scope="two independent chart conditions on the same 85 questions",
                track_names=TRACKS, shared_fields=sorted(PUBLIC_KEYS), common_hash_encoding=spec["canonical_hash"],
                all_17_cases_common_sha256=whole, contest_parent_form_sha256=digest((source/"form.json").read_bytes()),
                human_design_manifest_sha256=digest(human_manifest), champion_human_design_protocol_sha256=digest(PROTOCOL.read_bytes()),
                qizheng_manifest_sha256=digest(qizheng_bytes), organizer_only_key_sha256=key_hash,
                chart_rebuild_scripts=["scripts/build_champion_bodygraph.py","scripts/champion_qizheng_minutes.py","scripts/build_champion_qizheng.py"],
                receiver_plan="step-5/max, no tools, one independent request per case and chart; first C004 both, then receiver controls expansion",
                first_case="C004",first_case_champion_score=None, rows=rows,
                original_contest_champion=spec["human_baseline_by_year"], model_scores=None,
                organizer_only_key="champion-human-design-v1/private/scoring.json",
                source_precision="15 named double hours and two whole-hour reports. Source labels, archive IDs and answer keys stay with organizer.")
    raw=(json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode()
    out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists() and out.read_bytes()!=raw:
        raise ValueError("Existing handoff differs; select a new output")
    if not out.exists():
        with out.open("xb") as fp:
            fp.write(raw)
    return digest(raw)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--local-root",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    args=ap.parse_args()
    print(verify(args.local_root,args.out))
