"""Verify a built Hong Kong Moira packet set with independent numerical routines.

Optional: astronomy-engine==2.1.19 and pyswisseph==2.10.3.2. An external numerical
check only; no star catalog or ephemeris is distributed with the benchmark.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta
import os
from pathlib import Path
from zipfile import ZipFile

import astronomy
import swisseph as sw

from .qizheng import (ARCHIVE_SHA, AUDIT_SHA, CASES, HK_LAT, HK_LON, MANSIONS, NAMES,
                      angle_difference, file_hash, purple)
from .views import read_json, write_json

CATALOG_SHA = "a9e3fbc1ac121f36458e2829848b41913d5d13b90c2b8c905bfb3811cea55599"
BODIES = ("Sun", "Moon", "Venus", "Jupiter", "Mercury", "Mars", "Saturn")


def verify(parent, packets, archive, catalog):
    if file_hash(archive)!=ARCHIVE_SHA or file_hash(catalog)!=CATALOG_SHA:
        raise ValueError("Incorrect engine archive or fixed star reference")
    source = parent/"private/source-audit.json"
    if file_hash(source)!=AUDIT_SHA:
        raise ValueError("Wrong Hong Kong dates")
    audit=read_json(source)
    with ZipFile(archive) as zipped:
        lines=zipped.read("xunq-qizheng/upstream/moira_s.prop").decode("utf-16").splitlines()
    rules=dict(line.split("=",1) for line in lines if "=" in line)
    boundary_stars=[sid.strip() for sid in rules["stellar_names"].split(",")]
    if len(boundary_stars)!=28:
        raise ValueError("Expected the pinned 28 mansion markers")
    errors={key:[] for key in ("seven", "node_pair", "apogee", "purple", "lodge_degree", "life")}
    previous=Path.cwd()
    try:
        # The Swiss C file API on Windows cannot resolve every Unicode absolute path.
        os.chdir(catalog.parent)
        sw.set_ephe_path(".")
        for cid in CASES:
            data=read_json(packets/"packets"/f"{cid}.json")["chart"]
            stars=data["十一曜"]
            utc=datetime.fromisoformat(audit[cid]["utc"])
            birth=audit[cid]["birth"]
            local=datetime(*(birth[k] for k in ("year","month","day","hour","minute")))
            offset=local-utc.replace(tzinfo=None)
            t=astronomy.Time.Make(utc.year,utc.month,utc.day,utc.hour,utc.minute,0)
            tropical=[astronomy.Ecliptic(astronomy.GeoVector(getattr(astronomy.Body,name),t,True)).elon for name in BODIES]
            for name,angle in zip(NAMES[:7],tropical):
                errors["seven"].append(angle_difference(stars[name]["黄经"],angle))
            jd=sw.julday(utc.year,utc.month,utc.day,utc.hour+utc.minute/60)
            for key,name,code,shift in (("node_pair","计都",sw.TRUE_NODE,0),("node_pair","罗睺",sw.TRUE_NODE,180),
                                        ("apogee","月孛",sw.MEAN_APOG,0)):
                angle=sw.calc_ut(jd,code,sw.FLG_MOSEPH)[0][0]+shift
                errors[key].append(angle_difference(stars[name]["黄经"],angle))
            errors["purple"].append(angle_difference(stars["紫炁"]["黄经"],purple(utc)))
            starts=[]
            for marker in boundary_stars:
                pos=sw.fixstar_ut(","+marker,jd,sw.FLG_MOSEPH)[0][0]
                starts.append((pos-float(rules.get(marker,0)))%360)
            for entry in stars.values():
                dist=[(entry["黄经"]-origin)%360 for origin in starts]
                idx=dist.index(min(dist))
                if entry["宿"]!=MANSIONS[idx]:
                    raise ValueError("Independent reference selects a different mansion")
                errors["lodge_degree"].append(abs(dist[idx]-entry["入宿度"]))
            midnight=datetime(local.year,local.month,local.day)-offset
            start=astronomy.Time.Make(midnight.year,midnight.month,midnight.day,midnight.hour,midnight.minute,0)
            observer=astronomy.Observer(HK_LAT,HK_LON,0)
            sunrise=astronomy.SearchRiseSet(astronomy.Body.Sun,observer,astronomy.Direction.Rise,start,1)
            rise=sunrise.Utc()+offset
            degree=(tropical[0]+30*((local.hour+1)//2-(rise.hour+1)//2))%360
            errors["life"].append(angle_difference(degree,data["命度"]["黄经"]))
            if int(degree//30)!=int(data["命度"]["黄经"]//30):
                raise ValueError("Independent sunrise rule selected a different life palace")
    finally:
        os.chdir(previous)
        sw.close()
    limits={"seven":0.025,"node_pair":0.025,"apogee":0.025,"purple":0.00002,"lodge_degree":0.01,"life":0.025}
    for key,values in errors.items():
        if max(values)>limits[key]:
            raise ValueError(f"Independent {key} check exceeds {limits[key]} degrees")
    return {key:{"comparisons":len(e),"max_abs_error_deg":round(max(e),8)} for key,e in errors.items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("matched-pack","packets","source-zip","catalog","output"):
        parser.add_argument("--"+key,required=True,type=Path)
    a=parser.parse_args()
    result=verify(a.matched_pack.resolve(),a.packets.resolve(),a.source_zip.resolve(),a.catalog.resolve())
    write_json(a.output,result)
    for field,row in result.items():
        print(field,row["comparisons"],row["max_abs_error_deg"])


if __name__=="__main__":
    main()
