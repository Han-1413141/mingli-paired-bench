"""Prepare clock-verified Human Design charts for the six contest cases and archive 305."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path

from bodygraph_reference import reference
from mingli_paired.bodygraph import chart, position, topology

HK_PACKETS = {
    "C011":"adad4cd947007bd3a9d1a39afaf8d1440beedd6582b9b8373e61be5306976539",
    "C012":"c2e1fd06ff60e2d8f66f0ca4eacead3fa99677ae71a0b4923addd863aa9c7309",
    "C086":"f9476c61cf31d360ac5dd7a6696372f8a81c21622d4c0233a65ba8d90c63b704",
    "C092":"de70bc5ce0ea42dba8b0bf519549b7a9391e625cc373df4de49f4c2f68d3e2f9",
    "C110":"646ed438f018f7b2a2da926830077da32cba3c2ab72451f10ed1f70203d35cbe",
    "C111":"505657ce52fad86d5f6e8c740280c8cae08d05b24d2013780d36ff66bd7cf419",
}
LOCK = {
    "natal-migration-v1/private/source-audit.json":"78c441c7d4f4ce8ea1fec43a23a8fe9f09ed2a30b08c2a0445979c0385021a9f",
    "archive-chinese-v1.1/private/time-audit.jsonl":"4a5e6f1c58744072f52118ed9dca914ddc662aac23a604999b0f7456356a84db",
    "archive-integers-v1.1/participant/no_chart/questions.jsonl":"9f53ffeac9ac34130aa2f09862dffb362aff06ee23e84d6b1d8711690978f96b",
    "thousand-exam-v1.1/slot-index.jsonl":"81bad7bd783e024ce739717ee82570f2125e0ae063f3beabce231bc3d8fac8cc",
}
REFERENCE_PEOPLE = (
    ("Ra Uru Hu","1948-04-09T05:14:00+00:00",
     "51.5 57.5 51.1 2.1 1.1 25.3 20.6 7.6 10.1 7.3 12.1 48.3 33.6",
     "61.1 62.1 41.3 23.3 43.3 60.1 49.5 40.2 26.1 4.3 12.1 48.4 7.2"),
    ("Barack Obama","1961-08-05T05:24:00+00:00",
     "33.6 19.6 20.4 29.3 30.3 31.1 15.4 47.6 60.5 61.5 29.1 44.2 40.2",
     "2.2 1.2 38.5 59.4 55.4 2.6 21.4 56.4 41.5 60.4 4.3 44.3 59.6"),
    ("Joe Biden","1942-11-20T12:30:00+00:00",
     "14.4 8.4 3.5 59.1 55.1 43.3 14.5 44.6 62.5 16.5 20.3 46.4 31.6",
     "29.6 30.6 61.1 59.5 55.5 47.1 31.6 64.3 53.2 35.1 20.5 46.1 31.5"),
)
ORDER = "太阳 地球 月亮 北交点 南交点 水星 金星 火星 木星 土星 天王星 海王星 冥王星".split()
FIELDS = ("类型","人生角色","通道","已定义中心")
OFFSETS = (-15,-10,-5,0,5,10,15)


def read(root, name, expected=None):
    path = root / name
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != (expected or LOCK[name]):
        raise ValueError(f"Source digest differs: {name}")
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in raw.splitlines()]
    return json.loads(raw)


def save(path, data, rows=False):
    def encode(obj):
        return json.dumps(obj,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    raw = (("\n".join(map(encode,data)) if rows else encode(data))+"\n").encode()
    path.parent.mkdir(exist_ok=True,parents=True)
    if path.exists() and path.read_bytes()!=raw:
        raise ValueError(f"Output changed; select a new directory: {path.name}")
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(raw)
    return hashlib.sha256(raw).hexdigest()


def verified_chart(utc):
    result, numeric = chart(utc)
    independent, relative_seconds = reference(utc)
    disputed = []
    max_residual = 0
    alt = {}
    for side, values in independent.items():
        alt[side] = {}
        for body, longitude in values.items():
            second = position(longitude)
            first = result[side][body]
            alt[side][body] = second
            residual = abs((numeric["黄经"][side][body]-longitude+180)%360-180)
            max_residual = max(max_residual,residual)
            if first != second:
                disputed.append([side,body,first,second])
                if first.split(".")[0] == second.split(".")[0]:
                    result[side][body] = first.split(".")[0]+".?"
                else:
                    result[side][body] = None
    ref_topology = topology({int(s.split(".")[0]) for values in alt.values() for s in values.values()})
    ref_topology["人生角色"] = alt["人格"]["太阳"].split(".")[1]+"/"+alt["设计"]["太阳"].split(".")[1]
    for field in FIELDS:
        if result[field] != ref_topology[field]:
            disputed.append([field,result[field],ref_topology[field]])
            result[field] = None
    return result, dict(design_offset_days=numeric["两时点相隔日"],solar_arc=numeric["太阳黄经差_度"],
                        max_ecliptic_delta_deg=max_residual,design_time_delta_seconds=abs(
                        -86400*numeric["两时点相隔日"]-relative_seconds),disputed=disputed)


def check_examples():
    for name,utc,pers,des in REFERENCE_PEOPLE:
        result,_ = verified_chart(datetime.fromisoformat(utc))
        for label,target in (("人格",pers),("设计",des)):
            if [result[label][body] for body in ORDER] != target.split():
                raise ValueError(f"Published reference mismatch: {name} {label}")
        if name == "Ra Uru Hu" and (result["类型"] != "显示者" or result["人生角色"] != "5/1"
                or set(result["已定义中心"]) != {"脾","G","喉","意志","阿基那"}
                or result["通道"] != ["10-20","10-57","20-57","23-43","25-51"]):
            raise ValueError("Founder reference chart structure mismatch")


def record(utc, cid, group):
    nominal, diagnostic = verified_chart(utc)
    changes = set()
    changed_activations = set()
    for offset in OFFSETS:
        if offset == 0:
            continue
        sample,_ = verified_chart(utc+timedelta(minutes=offset))
        changes.update(f for f in FIELDS if nominal[f]!=sample[f])
        for side in ("设计","人格"):
            changed_activations.update(side+body for body in ORDER if nominal[side][body]!=sample[side][body])
    diagnostic.update(id=cid,clock_class=group,sampled_changes=sorted(changes),
                      changed_activations=sorted(changed_activations))
    return nominal,diagnostic


def summary(audit):
    return dict(records=len(audit),offset_minutes=OFFSETS,
                any_disputed_nominal=sum(bool(r["disputed"]) for r in audit),
                disputed_nominal_activations=sum(sum(d[0] in ("人格","设计") for d in r["disputed"]) for r in audit),
                solar_arc_max_abs_error=max(abs(r["solar_arc"]-88) for r in audit),
                design_time_max_delta_seconds=max(r["design_time_delta_seconds"] for r in audit),
                design_days_range=[min(r["design_offset_days"] for r in audit),max(r["design_offset_days"] for r in audit)],
                max_longitude_difference_degrees=max(r["max_ecliptic_delta_deg"] for r in audit),
                sensitivity={f:sum(f in r["sampled_changes"] for r in audit) for f in FIELDS},
                sensitivity_any_activation=sum(bool(r["changed_activations"]) for r in audit),
                source_clock_classes=dict(Counter(r["clock_class"] for r in audit)))


def build_hk(root,output):
    clocks = read(root,"natal-migration-v1/private/source-audit.json")
    audit,packets = [],{}
    for cid,digest in HK_PACKETS.items():
        source_name = f"migration/packets/no_chart/{cid}.json"
        if (root/source_name).is_file():
            packet = read(root,source_name,digest)
        else:
            # Public natal-migration builder retains case and question identifiers.
            # Hide them exactly as in the contest intake and verify the frozen bytes.
            path = root/f"natal-migration-v1/forms/no_chart/packets/{cid}.json"
            packet = json.loads(path.read_bytes())
            if packet.pop("case_id") != cid:
                raise ValueError("Unexpected source case")
            for number,question in enumerate(packet["questions"],1):
                question["item_id"] = str(number)
            raw = json.dumps(packet,ensure_ascii=False,separators=(",",":")).encode()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("Rebuilt intake differs from the frozen packet")
        if packet["chart"] is not None:
            raise ValueError("Expected frozen no-chart packet")
        result,report = record(datetime.fromisoformat(clocks[cid]["utc"]),cid,"reported_minute")
        packet["chart"] = result
        packets[cid] = save(output/"hong-kong/packets"/(cid+".json"),packet)
        audit.append(report)
    save(output/"private/hk-audit.jsonl",audit,True)
    save(output/"hong-kong/manifest.json",dict(track="human_design",packets=packets,questions=30,
         first_case="C011",freeze_reference="migration/registration.json",
         same_form_human_score=None,summary=summary(audit)))


def build_archive(root,output):
    parent = read(root,"archive-integers-v1.1/participant/no_chart/questions.jsonl")
    times = read(root,"archive-chinese-v1.1/private/time-audit.jsonl")
    index = read(root,"thousand-exam-v1.1/slot-index.jsonl")
    ids = [r["item_id"] for r in parent]
    if len(set(ids))!=305 or ids != [r["item_id"] for r in times] or ids != [
            r["item_id"] for r in index if r["section"]=="archive"]:
        raise ValueError("Archive reference order or membership changed")
    audit, rows = [], []
    for item,clock in zip(parent,times):
        utc = datetime.fromisoformat(clock["nominal_utc"]).replace(tzinfo=timezone.utc)
        result,report = record(utc,item["item_id"],clock["record_minute_class"])
        audit.append(report)
        rows.append({**item,"chart":result})
    digest = save(output/"archive/participant/questions.jsonl",rows,True)
    save(output/"private/archive-audit.jsonl",audit,True)
    save(output/"archive/manifest.json",dict(track="human_design",questions=len(rows),question_file_sha256=digest,
         compatible_section="thousand-exam-v1.1/archive",same_form_human_score=None,summary=summary(audit)))


def clock_precision(root, output):
    """Minute-grid stress tests for historically rounded archive civil clocks."""
    records = read(root, "archive-chinese-v1.1/private/time-audit.jsonl")
    margins = {"whole_hour":30, "half_hour":15, "other_minute":5}
    all_rows = []
    for row in records:
        group = row["record_minute_class"]
        margin = margins[group]
        utc = datetime.fromisoformat(row["nominal_utc"]).replace(tzinfo=timezone.utc)
        nominal,_ = verified_chart(utc)
        changes, activations = set(),set()
        for minute in range(-margin, margin+1):
            if not minute:
                continue
            other,_ = verified_chart(utc+timedelta(minutes=minute))
            changes.update(field for field in FIELDS if nominal[field]!=other[field])
            activations.update(side+name for side in ("人格","设计") for name in ORDER
                               if nominal[side][name]!=other[side][name])
        all_rows.append(dict(item_id=row["item_id"],clock_class=group,margin_minutes=margin,
                             changed_fields=sorted(changes),changed_activations=sorted(activations)))
    save(output/"private/archive-precision-sensitivity.jsonl",all_rows,True)
    groups = {}
    for group, margin in margins.items():
        subset = [r for r in all_rows if r["clock_class"]==group]
        groups[group] = dict(margin_minutes=margin, records=len(subset),
                             changed_fields={field:sum(field in r["changed_fields"] for r in subset)
                                             for field in FIELDS},
                             changed_activations=sum(bool(r["changed_activations"]) for r in subset))
    save(output/"archive/clock-sensitivity.json",dict(grid_step_minutes=1,groups=groups))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-root",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--scope",choices=("hong-kong","archive","clock-sensitivity","all"),default="all")
    args=parser.parse_args()
    if args.out.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Use a private output directory outside this repository")
    if version("astronomy-engine")!="2.1.19" or version("pyswisseph")!="2.10.3.2":
        raise ValueError("Install the two pinned ephemeris versions")
    check_examples()
    if args.scope in ("hong-kong","all"):
        build_hk(args.local_root,args.out)
    if args.scope in ("archive","all"):
        build_archive(args.local_root,args.out)
    if args.scope in ("clock-sensitivity","all"):
        clock_precision(args.local_root,args.out)


if __name__=="__main__":
    main()
