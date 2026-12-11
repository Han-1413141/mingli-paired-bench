"""Build single-chart Moira range packets and compare them with three frozen contest editions."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from functools import lru_cache
from itertools import product
import json
import math
from pathlib import Path
import shutil

import astronomy as astro
from champion_qizheng_minutes import BOX, CASES, DST_AMBIGUOUS, load_cases, inputs
from mingli_paired.qizheng import ARCHIVE_SHA, BRANCHES, MANSIONS, NAMES, file_hash
from mingli_paired.views import canonical_hash, read_json, read_rows, write_json

PUB = Path(__file__).resolve().parents[1]
HD_MANIFEST = "ed01130f90af24de107935703f3b5dd95fb8226cc2086c96328a75c4baa0a56e"
SCORING = "5d236e0a697011bae8418049e6ea0c4f718ad1ad60b3f8ad2f88f9b122e8d4e9"
FORM_HASHES = {"bazi":"81e112f5ea1511ea67a3a95dbbcb4e3c26c3a687b3191a4ef7f52602bd34e833",
               "ziwei":"d04bd28daf56ef1aaeddfb2f0cdc53912ae0e548c6d4eb7a9f03448f29b00a64"}
COMMON = {"reference_year","birth_calendar_year","gender","birth_time_precision","shared_context","questions"}
ANGLE_MARGIN, BOUNDARY_MARGIN = 0.025,0.001
SUNRISE_MARGIN = 10
GRADE = [{"year":2011,"hits":8,"questions":15},{"year":2015,"hits":15,"questions":35},
         {"year":2016,"hits":23,"questions":35}]

def checked(path,digest):
    if file_hash(path)!=digest:
        raise ValueError("Changed input: "+str(path.name))
    return read_json(path)

def branch_of_minute(t):
    return (int(t)//60+1)//2

def sunrise_minutes(day, offset, lon,lat):
    midnight=datetime(day.year,day.month,day.day)
    utc=midnight-timedelta(minutes=offset)
    start=astro.Time.Make(utc.year,utc.month,utc.day,utc.hour,utc.minute,0)
    rise=astro.SearchRiseSet(astro.Body.Sun,astro.Observer(lat,lon,0),astro.Direction.Rise,start,1)
    if rise is None:
        raise ValueError("Unsupported polar date")
    local=rise.Utc()+timedelta(minutes=offset)
    return (local-midnight).total_seconds()/60

@lru_cache(maxsize=48)
def sunrise_branches(day,offset,box):
    west,east,south,north=box
    values=[sunrise_minutes(day,offset,x,y) for x,y in product((west,east),(south,north))]
    lo=math.floor(min(values)-SUNRISE_MARGIN)
    hi=math.ceil(max(values)+SUNRISE_MARGIN)
    return sorted({branch_of_minute(t) for t in range(lo,hi+1)})

def span(degree,radius):
    low,high=degree-radius,degree+radius
    if low<0:
        return [(0,high),(360+low,360)]
    if high>=360:
        return [(0,high-360),(low,360)]
    return [(low,high)]

def angular_ranges(values):
    merged=[]
    for low,high in sorted(values):
        low=math.floor(low*10)/10
        high=math.ceil(high*10)/10
        if merged and low<=merged[-1][1]:
            merged[-1][1]=max(merged[-1][1],high)
        else:
            merged.append([low,high])
    return [f"{lo:.1f}–{hi:.1f}°" for lo,hi in merged]

class Position:
    def __init__(self):
        self.sectors=set()
        self.houses=set()
        self.ranges=[]
        self.lodges=defaultdict(list)

    def update(self,degree,starts,palaces):
        self.ranges.extend(span(degree,ANGLE_MARGIN))
        indices={(int((degree+e)%360//30)) for e in (-ANGLE_MARGIN,0,ANGLE_MARGIN)}
        self.sectors.update(BRANCHES[i] for i in indices)
        for houses in palaces:
            self.houses.update(houses[i] for i in indices)
        for i,start in enumerate(starts):
            width=(starts[(i+1)%28]-start)%360
            nominal=(degree-start)%360
            for relative in (nominal,nominal-360):
                margin=ANGLE_MARGIN+BOUNDARY_MARGIN
                if relative+margin>=0 and relative-margin<=width+2*BOUNDARY_MARGIN:
                    self.lodges[MANSIONS[i]].append((max(0,relative-margin),
                        min(width+2*BOUNDARY_MARGIN,relative+margin)))

    def view(self):
        return {"黄经":angular_ranges(self.ranges),
                "宫支":sorted(self.sectors,key=BRANCHES.index),
                "宫位":sorted(self.houses) or None,
                "宿及入宿度":{s:angular_ranges(self.lodges[s]) for s in MANSIONS if s in self.lodges}}

def derive(cid,row,cache):
    intervals=inputs(cid,row)
    box=BOX.get(row["profile"]["birth"]["place"])
    if cache["case_id"]!=cid or cache["box"]!=(list(box) if box else None):
        raise ValueError("Reference location mismatch")
    stars={name:Position() for name in NAMES}
    life=Position()
    palace_map={b:set() for b in BRANCHES}
    for data,(clock,offset) in zip(cache["rows"],intervals,strict=True):
        if (data["time"],data["offset"])!=(clock.isoformat(timespec="minutes"),offset):
            raise ValueError("Missing or reordered source minute")
        sequences=[]
        if box:
            h=branch_of_minute(60*clock.hour+clock.minute)
            solar=data["stars"][0]
            bearings=[(solar+30*(h-r))%360 for r in sunrise_branches(clock.date(),offset,box)]
            if min(abs((p-data["life"]+180)%360-180) for p in bearings)>1e-8:
                raise ValueError("Location envelope excludes native life calculation")
            old_life_index=data["houses"].index("命宫")
            for degree in bearings:
                centers={int((degree+d)%360//30) for d in (-ANGLE_MARGIN,0,ANGLE_MARGIN)}
                for idx in centers:
                    names=tuple(data["houses"][(j-idx+old_life_index)%12] for j in range(12))
                    sequences.append(names)
                    for b,n in zip(BRANCHES,names,strict=True):
                        palace_map[b].add(n)
                life.update(degree,data["mansions"],[])
        for name,degree in zip(NAMES,data["stars"],strict=True):
            stars[name].update(degree,data["mansions"],sequences)
    detail=("原卷按时辰记载，按该时辰全段排盘。" if cid not in ("C026","C029") else
            "原卷写8am。按整点前后各30分钟检验可能盘面。" if cid=="C026" else
            "原卷写18:00。按整点前后各30分钟检验可能盘面。")
    if cid in DST_AMBIGUOUS:
        detail+="并入按夏令钟表记时辰和已扣一小时夏令时两种读法。"
    if cid=="C027":
        detail+="原题只写国家，采用东西两种法定时差。"
    raw_life=life.view() if box else None
    if raw_life:
        raw_life["宫位"]=["命宫"]
    chart={"盘式":"七政四余本命盘（Moira 回归黄道，时间范围版）",
           "读法":"列表列出同一星曜在所列时地范围内的候选。只有一个值时，该字段在本卷口径下固定。角度向外取至0.1°，多项不表示等概率。",
           "时间依据":detail, "地点依据":("按题载城市所在范围估算平地日出，保留相邻时辰候选。" if box else
               "原卷没有给出城市。命度、十二宫及各曜宫位留空，保留地心宫支、宿与入宿度。"),
           "命度":raw_life,"身度":"与下列太阴同位。",
           "十二宫":{b:sorted(x) for b,x in palace_map.items()} if box else None,
           "十一曜":{n:p.view() for n,p in stars.items()}}
    var=sum(len(p.sectors)>1 or len(p.lodges)>1 for p in stars.values())
    return chart,dict(case_id=cid,minute_offset_pairs=len(intervals),
                     distinct_utc_minutes=len({t-timedelta(minutes=o) for t,o in intervals}),
                     offsets_minutes=sorted({o for _,o in intervals}),local_houses=bool(box),
                     variable_star_branch_or_mansion=var,
                     life_branch_candidates=(len(life.sectors) if box else None),
                     life_mansion_candidates=(len(life.lodges) if box else None))

def build(root,hd,cache,out):
    cases=load_cases(root)
    source_items={r["item_id"]:r for r in read_rows(root/"items.jsonl")}
    hm=checked(hd/"manifest.json",HD_MANIFEST)
    if hm["human_reference"]!=GRADE:
        raise ValueError("Different human comparison")
    forms={}
    for method,d in FORM_HASHES.items():
        path=root/"release-v0.1.0"/("human_paired_strict85-"+method)
        forms[method]=(path,checked(path/"form.json",d))
    cache_index=read_json(cache/"manifest.json")["files"]
    lock=checked(hd/"private/scoring.json",SCORING)
    packets, summary, digests = {},[],{}
    ordered=[]
    for cid,row in cases.items():
        packet=checked(hd/"participant/packets"/(cid+".json"),hm["packet_sha256"][cid])
        original_shared={k:v for k,v in packet.items() if k!="chart"}
        if set(original_shared)!=COMMON or len(original_shared["questions"])!=5:
            raise ValueError("Unexpected respondent fields")
        ids=None
        for method,(directory,form) in forms.items():
            original=read_json(directory/"packets"/(cid+".json"))
            if canonical_hash(original)!=form["packet_sha256"][cid]:
                raise ValueError("Original exam packet differs from its registered digest")
            ids=[i["item_id"] for i in form["items"] if i["case_id"]==cid]
            if ids!=[q["item_id"] for q in original["questions"]] or original.get("shared_context",[])!=packet["shared_context"]:
                raise ValueError("Original question order or common context changed")
            for i,(item_id,q,seen) in enumerate(zip(ids,original["questions"],packet["questions"],strict=True),1):
                item=source_items[item_id]
                if seen["item_id"]!=str(i) or q["question"]!=item["question"] or q["question"]!=seen["question"]:
                    raise ValueError("Question changed")
                if list(q["options"].items())!=list(seen["options"].items()) or list(q["options"].items())!=list(item["options"].items()):
                    raise ValueError("Option text, label or order changed")
        ordered.extend(ids)
        chart,audit=derive(cid,row,checked(cache/(cid+".json"),cache_index[cid]))
        packet["chart"]=chart
        if {k:v for k,v in packet.items() if k!="chart"}!=original_shared:
            raise ValueError("Modified common participant information")
        packets[cid]=packet
        summary.append(audit)
        digests[cid]=canonical_hash(original_shared)
    if ordered!=hm["ordered_item_ids"] or ordered!=[x["item_id"] for x in lock] or len(set(ordered))!=85:
        raise ValueError("Incomplete or reordered scoring set")
    out.mkdir(parents=True,exist_ok=False)
    folder=out/"participant/packets"
    folder.mkdir(parents=True)
    (out/"private").mkdir()
    for cid,packet in packets.items():
        write_json(folder/(cid+".json"),packet)
    shutil.copyfile(hd/"private/scoring.json",out/"private/scoring.json")
    write_json(out/"private/range-review.json",summary)
    manifest=dict(schema="champion-qizheng/1",track="qizheng_moira_range",form="human_paired_strict85",
                  source_archive_sha256=ARCHIVE_SHA,form_sha256=FORM_HASHES,
                  shared_human_design_manifest_sha256=HD_MANIFEST,
                  shared_only_sha256=digests,minute_cache_manifest_sha256=file_hash(cache/"manifest.json"),
                  case_ids=list(cases),ordered_item_ids=ordered,question_count=85,
                  packet_sha256={cid:file_hash(folder/(cid+".json")) for cid in cases},
                  scoring_file_sha256=SCORING,reference=GRADE,reference_total_hits=46,
                  observed_model_results=None,qizheng_practitioner_benchmark=None)
    write_json(out/"manifest.json",manifest)
    return manifest

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("root","human-design","cache","output"):
        ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args()
    build(a.root,a.human_design,a.cache,a.output)
    print("Created 17 single-chart packets / 85 questions")
