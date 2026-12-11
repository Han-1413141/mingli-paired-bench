"""Prepare the source-minute calculations for the 85-question champion comparison, offline."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from importlib import resources
from itertools import product
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

import tzdata
from mingli_paired.qizheng import (compile_archive, project, run_engine, file_hash)
from mingli_paired.views import read_json, read_rows, write_json, canonical_hash

CASES = ("C004","C005","C006", *(f"C{i:03}" for i in range(21,35)))
CASE_SHA = "97d17bd0f034338681ab1312577ae9270bdc5f93e88a03cdc346be50079bd370"
ITEM_SHA = "515cd6f580467cf7845ad645200f922cb077f9398704d3fa5269d62222715177"
SUBSET_SHA = "c39b7eb4bd932c7965a710ff4a5c586d82d073414f9eb7343503974ebd27921f"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
DST_AMBIGUOUS = {"C024","C025","C028","C034"}
# Outward-rounded geographic rectangles, ordered west, east, south, north.
# Taichung is enclosed by the larger main-island rectangle. No location is
# assigned to an unqualified territory name.
BOX = {
    "香港": (113+49/60,114+31/60,22+8/60,22+35/60),
    "中国大陆 唐山市": (117+31/60,119+19/60,38+55/60,40+28/60),
    "台湾台北": (121.45,121.66,24.96,25.22),
    "台湾台中": (119.,123.,21.,26.),
}

def load_cases(root):
    for file, expected in (("cases.jsonl",CASE_SHA),("items.jsonl",ITEM_SHA),("subsets.json",SUBSET_SHA)):
        if file_hash(root/file) != expected:
            raise ValueError("Unexpected source file: "+file)
    rows = {row["case_id"]:row for row in read_rows(root/"cases.jsonl")}
    return {cid:rows[cid] for cid in CASES}

def time_range(cid, birth):
    raw=birth["time_raw"]
    if cid in ("C026","C029"):
        if raw != {"C026":"08:00", "C029":"18:00"}[cid]:
            raise ValueError("Unexpected original clock notation")
        center = 60*int(raw[:2])
        return list(range(center-30,center+31))
    if raw not in [b+"时" for b in BRANCHES]:
        raise ValueError("No recorded time interval")
    start = 120*BRANCHES.index(raw[0])-60
    end = start+120 + (60 if cid in DST_AMBIGUOUS else 0)
    return list(range(start,end))

def zone(key):
    if tzdata.__version__ != "2025.2":
        raise ValueError("Use tzdata==2025.2 (IANA 2025b)")
    with resources.files("tzdata.zoneinfo").joinpath(*key.split("/")).open("rb") as stream:
        return ZoneInfo.from_file(stream,key=key)

def inputs(cid,row):
    birth=row["profile"]["birth"]
    base=datetime(*(birth[k] for k in ("year","month","day")))
    offsets={}
    keys=(birth["timezone"],) if cid!="C027" else ("Asia/Kuala_Lumpur","Asia/Kuching")
    for key in keys:
        z=zone(key)
        for minute in time_range(cid,birth):
            clock=base+timedelta(minutes=minute)
            local=clock.replace(tzinfo=z)
            if local.astimezone(timezone.utc).astimezone(z).replace(tzinfo=None)!=clock:
                raise ValueError("Nonexistent civil minute")
            delta=local.utcoffset()
            if not delta or delta.total_seconds()%60:
                raise ValueError("Unsupported source offset")
            offset=int(delta.total_seconds()/60)
            offsets.setdefault(offset,[]).append(clock)
    off={"+08:00":480,"+09:00":540,"+07:30":450}[birth["utc_offset"]]
    if off not in offsets or (cid in DST_AMBIGUOUS and set(offsets)!={540}):
        raise ValueError("Timezone source mismatch")
    if cid=="C027" and set(offsets)!={450,480}:
        raise ValueError("Missing East or West Malaysia")
    return [(clock,o) for o,clocks in offsets.items() for clock in clocks]

def compile_worker(engine,target):
    # The original per-minute calculation stays unchanged. Cache the immutable
    # resource initialization once per worker. Native CLI outputs are checked
    # at the first and last minute of every case before accepting the cache.
    s=(engine/"src/QizhengCli.java").read_text(encoding="utf-8")
    for old,new in [
        ("public static void main(String[] a)","private static boolean initialized;\n    public static void main(String[] a)"),
        ("AppRuntime.init(QizhengCli.class,a[0]);","if (!initialized) { AppRuntime.init(QizhengCli.class,a[0]);"),
        ('City.loadCities("cities.prop");','City.loadCities("cities.prop"); initialized = true; }')]:
        if s.count(old)!=1:
            raise ValueError("Unknown upstream initialization")
        s=s.replace(old,new)
    local=target/"QizhengCli.java"
    local.write_text(s,encoding="utf-8")
    cp=os.pathsep.join([str(engine/"classes"),str(engine/"upstream/lib/*")])
    subprocess.run(["javac","-encoding","UTF-8","-cp",cp,"-d",str(target),str(local),
                    str(Path(__file__).with_name("QizhengMinutes.java"))],check=True,capture_output=True)

def normalize(native, clock, offset):
    chart=project(native,(clock-timedelta(minutes=offset)).replace(tzinfo=timezone.utc))
    return dict(time=clock.isoformat(timespec="minutes"),offset=offset,life=native["life"]["longitude"],
                stars=[r["longitude"] for r in native["stars"]],
                mansions=[r["longitude"] for r in native["mansions"]],
                houses=[p["宫位"] for p in chart["十二宫"]])

def collect(engine, worker, cache, cid, row):
    dest=cache/(cid+".json")
    if dest.exists():
        raise FileExistsError(dest)
    birth=row["profile"]["birth"]
    box=BOX.get(birth["place"])
    # Geocentric angles are independent of the reference location. For unknown
    # locations, discard all native house values and treat this as a numerical
    # site only. No geographic value reaches the shared packet.
    lon,lat=((box[0]+box[1])/2,(box[2]+box[3])/2) if box else (0.,0.)
    times=inputs(cid,row)
    g=row["profile"]["gender"]
    lines="".join(f"{t:%Y-%m-%dT%H:%M}\t{lon}\t{lat}\t{o}\t{g}\n" for t,o in times)
    cp=os.pathsep.join([str(worker),str(engine/"classes"),str(engine/"upstream/lib/*")])
    command=["java","-Djava.security.manager=allow","-Xmx192m","-Dstdout.encoding=UTF-8",
             "-Dsun.stdout.encoding=UTF-8","-Dfile.encoding=UTF-8","-Djava.awt.headless=true",
             "-Duser.timezone=UTC","-Duser.home="+str(engine/"runtime"),"-cp",cp,
             "QizhengMinutes",str(engine/"upstream")]
    run=subprocess.run(command,input=lines.encode(),cwd=engine,capture_output=True,check=True,timeout=600)
    results=[]
    for data,(clock,off) in zip(run.stdout.splitlines(),times,strict=True):
        native=json.loads(data)
        if native["birth"]!=clock.strftime("%Y-%m-%dT%H:%M") or native["utcOffsetMinutes"]!=off:
            raise ValueError("Unexpected result order")
        results.append(normalize(native,clock,off))
    for i in (0,len(times)-1):
        clock,off=times[i]
        reference=normalize(run_engine(engine,clock,off,g,lon,lat),clock,off)
        if results[i]!=reference:
            raise ValueError("Resource caching altered the native result")
    if box is None:
        clock,off=times[0]
        other=normalize(run_engine(engine,clock,off,g,105.,10.),clock,off)
        if other["stars"]!=results[0]["stars"] or other["mansions"]!=results[0]["mansions"]:
            raise ValueError("A geocentric field depends on the observer")
    write_json(dest,dict(case_id=cid,box=box,rows=results))
    print(f"{cid}: {len(times)} minute/offset pairs, native endpoint comparison passed",flush=True)

def build(root,archive,cache):
    cases=load_cases(root)
    cache.mkdir(parents=True,exist_ok=False)
    with TemporaryDirectory() as td:
        workspace=Path(td)
        engine=compile_archive(archive,workspace)
        worker=workspace/"worker"
        worker.mkdir()
        compile_worker(engine,worker)
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda pair: collect(engine,worker,cache,*pair),cases.items()))
    write_json(cache/"manifest.json", dict(case_sha256=CASE_SHA,files={c:file_hash(cache/(c+".json")) for c in cases}))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("root","source-zip","cache"):
        ap.add_argument("--"+name,type=Path,required=True)
    args=ap.parse_args()
    build(args.root.resolve(),args.source_zip.resolve(),args.cache.resolve())
