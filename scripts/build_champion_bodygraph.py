"""Build the separate 85-question Human Design form from the released contest forms."""
from __future__ import annotations

import argparse
import inspect
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from importlib.metadata import version
from itertools import product
import json
import math
from pathlib import Path
from zoneinfo import ZoneInfo

from bodygraph_reference import reference
from build_bodygraph import ORDER, save
from mingli_paired.bodygraph import WHEEL, chart, topology

ROOT = Path(__file__).resolve().parents[1]
STRICT = "human_paired_strict85"
FULL = "human_paired100"
SOURCE = "release-v0.1.0"
FORM = f"{SOURCE}/{STRICT}-bazi/form.json"
REF_FORM = f"{SOURCE}/{STRICT}-ziwei/form.json"
FULL_FORM = f"{SOURCE}/{FULL}-bazi/form.json"
LOCK = {
    "cases.jsonl": "97d17bd0f034338681ab1312577ae9270bdc5f93e88a03cdc346be50079bd370",
    "items.jsonl": "515cd6f580467cf7845ad645200f922cb077f9398704d3fa5269d62222715177",
    "keys.jsonl": "b26b8fd85b2d2223cac31f64243ab91c70b598d89f1e14bc57af38ea184a3a8a",
    FORM: "81e112f5ea1511ea67a3a95dbbcb4e3c26c3a687b3191a4ef7f52602bd34e833",
    REF_FORM: "d04bd28daf56ef1aaeddfb2f0cdc53912ae0e548c6d4eb7a9f03448f29b00a64",
    FULL_FORM: "b862eac7961447593ccaf791ee5e7f8568bc20d16991d5ff6df759ed72faef4e",
    "data/protocols/tracks.json": "6160fe0b8d9d280d168716ceb5015bbabd61de2326ab788e45d9483fd94dc137",
    "data/human/item_scores_2015.json": "3a414f644eb84a604781cbc872a5d24ffde5c0bb0f2f9bd2d76b032dfc480ecc",
}
SIDES = ("人格", "设计")
HOURS = "子丑寅卯辰巳午未申酉戌亥"
# Broad upper allowances (degrees/day), above longitudinal extrema used by
# Swiss Ephemeris's Java transit search. Treat the true node separately.
SPEED = dict(zip("太阳 地球 月亮 北交点 南交点 水星 金星 火星 木星 土星 天王星 海王星 冥王星".split(),
                 (2, 2, 32, 2, 2, 5, 3, 2, 1, 1, 1, 1, 1)))
STEP_MIN = 4
DESIGN_FACTOR = 1.20  # d(design)/d(birth) = sun_speed_birth / sun_speed_design
ANGLE_ALLOWANCE = 0.001  # extra angular slack in degrees
DAY = 86400


def checked(root, name):
    data = (root / name).read_bytes()
    if name.startswith("data/"):
        data = data.replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != LOCK[name]:
        raise ValueError(f"Source changed: {name}")
    if name.endswith(".jsonl"):
        return [json.loads(line) for line in data.splitlines()]
    return json.loads(data)


def digest_obj(obj):
    return sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def clocks(case):
    birth = case["profile"]["birth"]
    if not birth["place"] or not birth["timezone"]:
        return [], []
    raw = birth["time_raw"]
    day = datetime(birth["year"], birth["month"], birth["day"])
    branch = birth["approximate"]
    if branch:
        branch_no = HOURS.index(raw[0])
        if branch_no == 0 or raw[1:] != "时" or raw not in birth["raw"]:
            raise ValueError("Unreviewed branch convention")
        start = day + timedelta(hours=2 * branch_no - 1)
        stop = start + timedelta(hours=2)
    else:
        # Source prints only a whole hour. Allow half an hour either side as
        # the declared sensitivity convention. It is not a measured clock error.
        if (case["case_id"], raw) not in {("C026", "08:00"), ("C029", "18:00")}:
            raise ValueError("Unreviewed reported clock")
        label = datetime.fromisoformat(day.date().isoformat() + "T" + raw)
        start, stop = label - timedelta(minutes=30), label + timedelta(minutes=30)
    zones = [birth["timezone"]]
    if birth["place"] == "马来西亚":
        zones = ["Asia/Kuala_Lumpur", "Asia/Kuching"]
    evidence, bounds = [], []
    for name in zones:
        zone = ZoneInfo(name)
        local_start, local_stop = (d.replace(tzinfo=zone) for d in (start, stop))
        if local_start.utcoffset() != local_stop.utcoffset():
            raise ValueError("Unreviewed clock transition")
        offsets = [("civil", local_start.utcoffset())]
        # A bare branch leaves open whether the setter removed summer time.
        if branch and local_start.dst():
            offsets.append(("standard_when_branch_unqualified", local_start.utcoffset() - local_start.dst()))
        for interpretation, offset in offsets:
            low, high = ((d - offset).replace(tzinfo=timezone.utc) for d in (start, stop))
            bounds.append((low, high))
            evidence.append(dict(zone=name, interpretation=interpretation, offset_minutes=offset.total_seconds()/60,
                                 local=[start.isoformat(), stop.isoformat()], utc=[low.isoformat(), high.isoformat()]))
    merged = []
    for low, high in sorted(bounds):
        if merged and low <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(high, merged[-1][1]))
        else:
            merged.append((low, high))
    return evidence, merged


def cells(longitude, radius):
    """All 384-way bins intersecting a closed unwrapped angular interval."""
    width = 360 / 384
    low = math.floor((longitude - 302 - radius) / width)
    high = math.floor((longitude - 302 + radius) / width)
    return {(WHEEL[(cell % 384) // 6], cell % 6 + 1) for cell in range(low, high + 1)}


def graph_candidates(positions):
    fixed = set()
    variable = []
    for values in positions.values():
        gates = {gate for gate, line in values}
        if len(gates) == 1:
            fixed |= gates
        else:
            variable.append(gates)
    for gates in product(*variable):
        yield topology(fixed | set(gates))


def project(case):
    evidence, intervals = clocks(case)
    activations = defaultdict(set)
    structures = defaultdict(set)
    bins = 0
    for start, stop in intervals:
        low = start
        while low < stop:
            high = min(low + timedelta(minutes=STEP_MIN), stop)
            center = low + (high - low)/2
            half_days = (high - low).total_seconds() / 2 / DAY
            _, first = chart(center)
            second, _ = reference(center)
            for engine in [first["黄经"], second]:
                local = {}
                for side in SIDES:
                    factor = DESIGN_FACTOR if side == "设计" else 1
                    for body in ORDER:
                        radius = half_days * SPEED[body] * factor + ANGLE_ALLOWANCE
                        values = cells(engine[side][body], radius)
                        local[side, body] = values
                        activations[side, body].update(values)
                p = {line for _, line in local["人格", "太阳"]}
                d = {line for _, line in local["设计", "太阳"]}
                structures["人生角色"].update(f"{a}/{b}" for a, b in product(p,d))
                for graph in graph_candidates(local):
                    for field, value in graph.items():
                        structures[field].add(tuple(value) if isinstance(value,list) else value)
            low = high
            bins += 1
    packet_chart = {}
    fixed_lines = 0
    fixed_gates = 0
    for side in SIDES:
        packet_chart[side] = {}
        for body in ORDER:
            values = sorted(activations[side, body])
            if not values:
                raise ValueError("Missing ephemeris data")
            opts = [f"{gate}.{line}" for gate,line in values]
            packet_chart[side][body] = opts[0] if len(opts) == 1 else opts
            fixed_lines += int(len(opts) == 1)
            fixed_gates += int(len({gate for gate,line in values}) == 1)
    variants = {}
    for field in ("通道", "已定义中心", "类型", "人生角色"):
        opts = sorted(structures[field])
        packet_chart[field] = opts[0] if len(opts) == 1 else None
        if len(opts) > 1:
            variants[field] = opts
    if variants:
        packet_chart["未定结构的候选"] = variants
    return dict(clock_scenarios=evidence, sampled_cells=bins, n_fixed_lines=fixed_lines,
                n_fixed_gates=fixed_gates, uncertain_structure=list(variants), chart=packet_chart)


def cached_chart(case, out, signature):
    path = out/"private"/"charts"/(case["case_id"] + ".json")
    stamp = digest_obj([signature, case])
    if path.exists():
        row = json.loads(path.read_bytes())
        if row["stamp"] != stamp or digest_obj(row["projection"]) != row["sha256"]:
            raise ValueError(f"Changed chart cache: {path}")
    else:
        projection = project(case)
        row = dict(stamp=stamp, projection=projection, sha256=digest_obj(projection))
        save(path, row)
    return row["projection"]


def build(local, out):
    cases = {r["case_id"]: r for r in checked(local, "cases.jsonl")}
    items = {r["item_id"]: r for r in checked(local, "items.jsonl")}
    keys = {r["item_id"]: r for r in checked(local, "keys.jsonl")}
    forms = [checked(local, name) for name in (FORM, REF_FORM, FULL_FORM)]
    strict, ziwei, full = forms
    tracks = checked(ROOT, "data/protocols/tracks.json")["tracks"]
    strict_ids = [r["item_id"] for r in strict["items"]]
    full_ids = [r["item_id"] for r in full["items"]]
    if (strict["items"] != ziwei["items"] or
            strict["items"] != [r for r in full["items"] if r["year"] != 2012] or
            strict_ids != tracks[STRICT]["item_ids"] or full_ids != tracks[FULL]["item_ids"]):
        raise ValueError("Frozen forms disagree")
    excluded = [r["case_id"] for r in full["items"] if r["item_id"] not in strict_ids]
    if set(excluded) != {"C007", "C008", "C009"} or any(clocks(cases[cid])[0] for cid in excluded):
        raise ValueError("Unreviewed exclusion")
    versions = {name: version(name) for name in ("tzdata", "astronomy-engine", "pyswisseph")}
    engine_hashes = {p.name: sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in (
        Path(__file__), ROOT/"src/mingli_paired/bodygraph.py", ROOT/"scripts/bodygraph_reference.py")}
    signature = digest_obj([versions, SPEED, STEP_MIN, DESIGN_FACTOR, ANGLE_ALLOWANCE, HOURS, ORDER,
                            engine_hashes["bodygraph.py"], engine_hashes["bodygraph_reference.py"],
                            *[inspect.getsource(fn) for fn in (clocks, cells, graph_candidates, project)]])
    rows, packets, scoring = [], {}, []
    for cid in dict.fromkeys(r["case_id"] for r in strict["items"]):
        case = cases[cid]
        shared = None
        for kind, frm in zip((f"{STRICT}-bazi",f"{STRICT}-ziwei",f"{FULL}-bazi"), forms):
            packet = json.loads((local/SOURCE/kind/"packets"/f"{cid}.json").read_bytes())
            if digest_obj(packet) != frm["packet_sha256"][cid]:
                raise ValueError("Source packet changed")
            common = {k:packet[k] for k in ("case_id", "reference_year", "questions")}
            common["shared_context"] = packet.get("shared_context", [])
            if shared is not None and shared != common:
                raise ValueError("Question or shared context changed")
            shared = common
        if shared["case_id"] != cid or shared["reference_year"] != case["year"]:
            raise ValueError("Source identification mismatch")
        data = cached_chart(case, out, signature)
        blind = dict(reference_year=case["year"], birth_calendar_year=case["profile"]["birth"]["year"],
                     gender=case["profile"]["gender"],
                     birth_time_precision=("原题只记时辰" if case["profile"]["birth"]["approximate"] else "原题报整点"),
                     shared_context=shared["shared_context"], questions=[],
                     chart=data["chart"])
        ids = [r["item_id"] for r in strict["items"] if r["case_id"] == cid]
        if ids != [q["item_id"] for q in shared["questions"]]:
            raise ValueError("Packet order changed")
        for n,q in enumerate(shared["questions"],1):
            item = items[q["item_id"]]
            if item["question"] != q["question"] or list(item["options"].items()) != list(q["options"].items()):
                raise ValueError("Source options or question changed")
            blind["questions"].append(dict(item_id=str(n), question=q["question"], options=q["options"]))
            scoring.append(dict(case_id=cid, serial=str(n), item_id=q["item_id"],
                                accepted_answers=keys[q["item_id"]]["accepted_answers"]))
        packets[cid] = save(out/"participant/packets"/f"{cid}.json", blind)
        rows.append(dict(case_id=cid, year=case["year"], questions=len(ids),
                         input_time=case["profile"]["birth"]["time_raw"], fixed_gate_lines=data["n_fixed_lines"],
                         fixed_gates=data["n_fixed_gates"], uncertain_structure=data["uncertain_structure"]))
        print(cid, data["n_fixed_lines"], data["n_fixed_gates"], flush=True)
    if strict_ids != [s["item_id"] for s in scoring] or len(scoring) != 85:
        raise ValueError("Incomplete strict form")
    save(out/"private/scoring.json", scoring)
    champion = checked(ROOT, "data/human/item_scores_2015.json")
    hits = dict(zip(champion["item_ids"], next(e["hits_in_item_order"] for e in champion["entries"]
                                              if e["entry_id"] == "2015-R01"), strict=True))
    summary = dict(schema="champion-human-design/1", form=STRICT, cases=len(rows), questions=len(scoring),
                   chart_rows=rows, parent_form_sha256=LOCK[FORM], ordered_item_ids=strict_ids,
                   packet_sha256=packets, input_digests=LOCK, code_sha256=engine_hashes, versions=versions,
                   human_reference=tracks[STRICT]["human_rows"], excluded_2012_cases=sorted(set(excluded)),
                   observed_model_results=None, human_design_practitioner_scores=None,
                   question_count_2015_with_champion_item_records=len(hits))
    save(out/"manifest.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(args.local_root, args.out)
