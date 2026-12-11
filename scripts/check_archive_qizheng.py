"""Check source clock precision for the Moira and Human Design archive intersection."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import os
from pathlib import Path
from zipfile import ZipFile

import astronomy as astro
import swisseph as sw

from build_archive_qizheng import (HUMAN, HD_PRECISION, SLOTS, check_inputs, save_rows, time_parameters)
from mingli_paired.qizheng import ARCHIVE_SHA, MANSIONS, NAMES, angle_difference, file_hash, purple
from mingli_paired.qizheng_verify import CATALOG_SHA
from mingli_paired.views import read_json, read_rows, write_json

MARGINS={"whole_hour":30,"half_hour":15,"other_minute":5}
LABELS=("命宫","命度所在宿","曜所在宫支","曜所在宿")
BODIES=(sw.SUN,sw.MOON,sw.VENUS,sw.JUPITER,sw.MERCURY,sw.MARS,sw.SATURN)
HD_AUDIT="human-design-v1/private/archive-audit.jsonl"
HD_AUDIT_SHA="ec852fe18ced7ec5bc9d7ed97055fd5e5e4c362a8a56aacb68a4eda98f39488f"


def julian(t):
    return sw.julday(t.year,t.month,t.day,t.hour+t.minute/60+t.second/3600)


def planets(t):
    jd=julian(t)
    angles=[sw.calc_ut(jd,body,sw.FLG_MOSEPH)[0][0] for body in BODIES]
    node=sw.calc_ut(jd,sw.TRUE_NODE,sw.FLG_MOSEPH)[0][0]
    return angles+[node,(node+180)%360,purple(t),sw.calc_ut(jd,sw.MEAN_APOG,sw.FLG_MOSEPH)[0][0]]


def signature_native(chart):
    sectors={p["宫支"]:i for i,p in enumerate(chart["十二宫"])}
    return (sectors[chart["命度"]["宫支"]], MANSIONS.index(chart["命度"]["宿"]),
            tuple(sectors[chart["十一曜"][n]["宫支"]] for n in NAMES),
            tuple(MANSIONS.index(chart["十一曜"][n]["宿"]) for n in NAMES))


def scan_case(clock,chart,audit,star_ids,rules):
    local,utc,offset,engine_utc=time_parameters(clock)
    legal=local-utc.replace(tzinfo=None)
    lat,lon=clock["latitude"],clock["longitude"]
    margin=MARGINS[clock["record_minute_class"]]
    def bounds(t):
        jd=julian(t)
        return [(sw.fixstar_ut(","+s,jd,sw.FLG_MOSEPH)[0][0]-float(rules.get(s,0)))%360 for s in star_ids]
    starts=bounds(utc)
    # Less than 31 minutes each way. Use interpolated bounds only for speed; check a direct midpoint.
    delta=timedelta(minutes=margin+1)
    before,after=bounds(utc-delta),bounds(utc+delta)
    rates=[((b-a+180)%360-180)/(2*(margin+1)) for a,b in zip(before,after)]
    if any(angle_difference((a+d*(margin+1))%360,m) > 0.00003 for a,d,m in zip(before,rates,starts)):
        raise ValueError("Fixed-star interpolation failed")
    @lru_cache(maxsize=6)
    def rise(day,sec):
        midnight=datetime.combine(day,datetime.min.time())-timedelta(seconds=sec)
        t=astro.Time.Make(midnight.year,midnight.month,midnight.day,midnight.hour,midnight.minute,midnight.second)
        inst=astro.SearchRiseSet(astro.Body.Sun,astro.Observer(lat,lon,0),astro.Direction.Rise,t,1)
        return inst.Utc()+timedelta(seconds=sec)
    def position(t,zone):
        moment=t.replace(tzinfo=None)+zone
        angles=planets(t)
        local_rise=rise(moment.date(),int(zone.total_seconds()))
        bearing=(angles[0]+30*((moment.hour+1)//2-(local_rise.hour+1)//2))%360
        elapsed=(t-utc).total_seconds()/60
        b=[(s+q*elapsed)%360 for s,q in zip(starts,rates)]
        indices=[min(range(28),key=lambda i:(x-b[i])%360) for x in angles+[bearing]]
        sig=(int(bearing//30),indices[-1],tuple(int(x//30) for x in angles),tuple(indices[:-1]))
        return sig, angles, bearing, b
    native=signature_native(chart)
    exact,angles,life,b=position(utc,legal)
    represented,eangles,elife,eb=position(engine_utc,timedelta(minutes=offset))
    dateq=clock["record_minute_class"]
    changes=set()
    for minutes in range(-margin,margin+1):
        sampled,*_=position(utc+timedelta(minutes=minutes),legal)
        changes.update(l for l,x,y in zip(LABELS,sampled,exact) if x!=y)
    errors=[angle_difference(x,chart["十一曜"][name]["黄经"]) for x,name in zip(eangles,NAMES)]
    bound_errors=[angle_difference(x,y) for x,y in zip(eb,audit["mansion_starts"])]
    return dict(item_id=clock["item_id"],clock_class=dateq,margin_minutes=margin,sampled_minutes=margin*2+1,
                engine_ut_offset_error_seconds=(engine_utc-utc).total_seconds(),
                nominal_disagreement=[l for l,x,y in zip(LABELS,native,represented) if x!=y],
                clock_representation_disagreement=[l for l,x,y in zip(LABELS,exact,represented) if x!=y],
                changed_fields=sorted(changes),max_planet_error_deg=round(max(errors),8),
                max_boundary_error_deg=round(max(bound_errors),8),
                life_error_deg=round(angle_difference(elife,chart["命度"]["黄经"]),8))


def retain_rows(path,rows):
    if path.exists():
        if list(read_rows(path))!=rows:
            raise ValueError("Existing analysis file differs from its rebuilt content")
    else:
        save_rows(path,rows)


def retain_json(path,value):
    if path.exists():
        if read_json(path)!=value:
            raise ValueError("Existing summary differs from its rebuilt content")
    else:
        write_json(path,value)


def run(local,pack,archive,catalog):
    if file_hash(archive)!=ARCHIVE_SHA or file_hash(catalog)!=CATALOG_SHA or file_hash(local/HD_AUDIT)!=HD_AUDIT_SHA:
        raise ValueError("Unexpected independent data")
    parent,clocks=check_inputs(local)
    by_id={r["item_id"]:r for r in clocks}
    expected={r["item_id"]:r for r in parent}
    packet_path=pack/"participant/questions.jsonl"
    if file_hash(packet_path)!=read_json(pack/"manifest.json")["questions_sha256"]:
        raise ValueError("Chart set has changed")
    rows=list(read_rows(packet_path))
    with ZipFile(archive) as z:
        lines=z.read("xunq-qizheng/upstream/moira_s.prop").decode("utf-16").splitlines()
    rules=dict(line.split("=",1) for line in lines if "=" in line)
    star_ids=[s.strip() for s in rules["stellar_names"].split(",")]
    reports=[]
    diagnostics={r["item_id"]:r for r in read_rows(pack/"private/time-audit.jsonl")}
    hd={r["item_id"]:r for r in read_rows(local/HD_PRECISION)}
    hd_audit={r["id"]:r for r in read_rows(local/HD_AUDIT)}
    previous=Path.cwd()
    try:
        os.chdir(catalog.parent)
        sw.set_ephe_path(".")
        for r in rows:
            qid=r["item_id"]
            if {k:v for k,v in r.items() if k!="chart"}!=expected[qid]:
                raise ValueError("Question and common fields changed")
            v=scan_case(by_id[qid],r["chart"],diagnostics[qid],star_ids,rules)
            v.update(human_design_nominal_disputed=bool(hd_audit[qid]["disputed"]),
                     human_design_changed_fields=hd[qid]["changed_fields"],
                     human_design_changed_activations=bool(hd[qid]["changed_activations"]))
            reports.append(v)
    finally:
        os.chdir(previous)
        sw.close()
    subsets={"matched_nominal":[r["item_id"] for r in reports]}
    strict=[]
    high=[]
    for row in reports:
        if (not row["nominal_disagreement"] and not row["clock_representation_disagreement"]
                and not row["changed_fields"] and not row["human_design_nominal_disputed"]
                and not row["human_design_changed_fields"]):
            strict.append(row["item_id"])
            if not row["human_design_changed_activations"]:
                high.append(row["item_id"])
    subsets["both_discrete_structure_stable"]=strict
    subsets["both_including_all_human_design_activations_stable"]=high
    retain_rows(pack/"private/clock-sensitivity.jsonl",reports)
    retain_json(pack/"private/paired-subsets.json",subsets)
    human_rows={q["item_id"]:q for q in read_rows(local/HUMAN)}
    issued={}
    for title,members in subsets.items():
        keep=set(members)
        paired=[q for q in rows if q["item_id"] in keep]
        if [q["item_id"] for q in paired]!=members:
            raise ValueError("Paired subset must retain original question order")
        issued[title]={}
        for track,qs in (("qizheng_moira",paired),("human_design",[human_rows[q] for q in members])):
            dest=pack/"paired"/title/track/"questions.jsonl"
            dest.parent.mkdir(parents=True,exist_ok=True)
            retain_rows(dest,qs)
            issued[title][track]=file_hash(dest)
    stats={}
    for k in MARGINS:
        s=[r for r in reports if r["clock_class"]==k]
        stats[k]=dict(items=len(s),margin_minutes=MARGINS[k],changed_any=sum(bool(r["changed_fields"]) for r in s),
                      changed_by_field={f:sum(f in r["changed_fields"] for r in s) for f in LABELS},
                      joint_stable=sum(r["item_id"] in strict for r in s))
    strata_file=local/"archive-integers-v1.1/slot-index.jsonl"
    if file_hash(strata_file)!="9ef66f1dff3e3c491c196f829e10fea7c44d31646b36e212a77c56a4c528bc0b":
        raise ValueError("Unregistered event categories")
    events={q["item_id"]:q["stratum"] for q in read_rows(strata_file)}
    event_totals={title:dict(Counter(events[q] for q in members)) for title,members in subsets.items()}
    report=dict(schema="mingli-qizheng-archive-precision/1",eligible=len(rows),excluded=len(parent)-len(rows),
                shared_question_bytes="same decoded base question and common fields per ID, original order",
                represented_exactly=sum(r["engine_ut_offset_error_seconds"]==0 for r in reports),
                seconds_rounded=sum(r["engine_ut_offset_error_seconds"]!=0 for r in reports),
                represented_nominal_disagreement=sum(bool(r["nominal_disagreement"]) for r in reports),
                exact_ut_index_disagreement=sum(bool(r["clock_representation_disagreement"]) for r in reports),
                changed_discrete_fields_across_clock_grid=sum(bool(r["changed_fields"]) for r in reports),
                total_sampled_minutes=sum(r["sampled_minutes"] for r in reports),
                max_planet_error_deg=max(r["max_planet_error_deg"] for r in reports),
                max_bound_error_deg=max(r["max_boundary_error_deg"] for r in reports),
                max_life_error_deg=max(r["life_error_deg"] for r in reports),
                human_design_nominal_disputed=sum(r["human_design_nominal_disputed"] for r in reports),
                human_design_any_structure_changes=sum(bool(r["human_design_changed_fields"]) for r in reports),
                human_design_any_activation_changes=sum(r["human_design_changed_activations"] for r in reports),
                paired_count={k:len(v) for k,v in subsets.items()},clock_groups=stats,
                human_design_nominal_audit_sha256=HD_AUDIT_SHA,paired_files_sha256=issued,events=event_totals)
    retain_json(pack/"comparison.json",report)
    return report


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    for key in ("local-root","output-pack","source-zip","catalog"):
        arg.add_argument("--"+key,required=True,type=Path)
    a=arg.parse_args()
    print(run(a.local_root.resolve(),a.output_pack.resolve(),a.source_zip.resolve(),a.catalog.resolve()))

