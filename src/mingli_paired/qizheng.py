"""Prepare Hong Kong exam packets with the eleven luminaries of the pinned Moira school.

A verified external source archive is compiled and called locally. No network or model client.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .views import canonical_hash, read_json, write_json

TRACK = "qizheng_moira"
ARCHIVE_SHA = "3858ec0f0100ddcd286fcd8f0aa295e0e7756facf3e999f368b5854e5eda33da"
COHORT_SHA = "21a26c939aeeb523a9387c8ca9f471de1d21f61bf683da53e92ff3539de9930e"
AUDIT_SHA = "78c441c7d4f4ce8ea1fec43a23a8fe9f09ed2a30b08c2a0445979c0385021a9f"
NAMES = "太阳 太阴 金星 木星 水星 火星 土星 计都 罗睺 紫炁 月孛".split()
BRANCHES = "戌酉申未午巳辰卯寅丑子亥"
HOUSES = set("命宫 财帛 兄弟 田宅 男女 奴仆 夫妻 疾厄 迁移 官禄 福德 相貌".split())
MANSIONS = "娄 胃 昴 毕 觜 参 井 鬼 柳 星 张 翼 轸 角 亢 氐 房 心 尾 箕 斗 牛 女 虚 危 室 壁 奎".split()
HK_LON = 114 + 10/60 + 27.6/3600
HK_LAT = 22 + 18/60 + 7.3/3600
CASES = ("C011", "C012", "C086", "C092", "C110", "C111")


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def angle_difference(left, right):
    return abs((left-right+180) % 360-180)


def purple(utc):
    epoch = datetime(1975, 3, 13, 16, tzinfo=timezone.utc)
    return (230.5 + (utc-epoch)/timedelta(days=1)*360/10227.1792) % 360


def compile_archive(archive, workspace):
    if file_hash(archive) != ARCHIVE_SHA:
        raise ValueError("Unexpected third-party source archive")
    with ZipFile(archive) as zipped:
        for member in zipped.infolist():
            if not (workspace / member.filename).resolve().is_relative_to(workspace.resolve()):
                raise ValueError("Invalid archive member")
        zipped.extractall(workspace)
    engine = workspace / "xunq-qizheng"
    subprocess.run([sys.executable, "build.py"], cwd=engine, capture_output=True, timeout=120, check=True)
    return engine


def run_engine(engine, clock, offset, gender, lon=HK_LON, lat=HK_LAT):
    if gender not in ("male", "female") or clock.second or clock.microsecond:
        raise ValueError("Expected a registered minute and recorded gender")
    args = ["java", "-Djava.security.manager=allow", "-Xmx192m", "-Dstdout.encoding=UTF-8",
            "-Dsun.stdout.encoding=UTF-8", "-Dfile.encoding=UTF-8", "-Djava.awt.headless=true",
            "-Duser.timezone=UTC", "-Duser.home="+str(engine/"runtime"), "-cp",
            os.pathsep.join([str(engine/"classes"), str(engine/"upstream/lib/*")]), "QizhengCli",
            str(engine/"upstream"), clock.strftime("%Y-%m-%dT%H:%M"), str(lon), str(lat), str(offset),
            gender, "natal"]
    run = subprocess.run(args, cwd=engine, capture_output=True, timeout=30)
    if run.returncode:
        raise RuntimeError("Offline calculation failed; use a JDK 17 or 21 with the specified source archive")
    return json.loads(run.stdout)


def project(native, utc):
    if native["version"] != "20261031.1" or native["engine"] != "Moira cef5425":
        raise ValueError("Wrong engine version")
    sectors = native["houses"]
    bounds = native["mansions"]
    stars = native["stars"]
    if ([p["branch"] for p in sectors] != list(BRANCHES) or {p["name"] for p in sectors} != HOUSES
            or [b["name"][0] for b in bounds] != MANSIONS or [s["name"] for s in stars] != NAMES):
        raise ValueError("Incomplete or foreign chart")
    starts = [b["longitude"] for b in bounds]
    widths = [(starts[(i+1)%28]-x)%360 for i,x in enumerate(starts)]
    if min(widths)<=0 or abs(sum(widths)-360)>1e-7:
        raise ValueError("Mansion boundaries are unordered")
    def position(degree):
        if not (math.isfinite(degree) and 0 <= degree < 360):
            raise ValueError("Invalid longitude")
        i = next(i for i in range(28) if (degree-starts[i])%360 < widths[i])
        h = int(degree//30)
        return {"黄经": round(degree, 5), "宫支": BRANCHES[h], "宫位": sectors[h]["name"],
                "宿": MANSIONS[i], "入宿度": round((degree-starts[i])%360, 5)}
    clean = {star["name"]:position(star["longitude"]) for star in stars}
    for star in stars:
        row=clean[star["name"]]
        if star["house"]!=row["宫位"] or star["mansion"][0]!=row["宿"]:
            raise ValueError("House or mansion inconsistent with actual longitude")
    life, body = position(native["life"]["longitude"]), position(native["self"]["longitude"])
    if (life["宫位"]!="命宫" or body!=clean["太阴"]
            or angle_difference(clean["计都"]["黄经"]+180,clean["罗睺"]["黄经"])>0.00002
            or angle_difference(clean["紫炁"]["黄经"],purple(utc))>0.00002):
        raise ValueError("Natal reference points do not match this school")
    return {"盘式":"七政四余本命盘（Moira 回归黄道，360 度制）","命度":life,"身度":body,
            "十二宫":[{"宫支":h["branch"],"宫位":h["name"]} for h in sectors],"十一曜":clean}


def build(archive, parent, output):
    if output.exists():
        raise FileExistsError(output)
    hand = read_json(parent/"handoff.json")
    audit_file = parent/"private/source-audit.json"
    if tuple(hand["case_ids"]) != CASES or file_hash(audit_file) != AUDIT_SHA:
        raise ValueError("Unexpected Hong Kong cohort or birth evidence")
    audit = read_json(audit_file)
    cohort, packets, chart_hashes = [], {}, {}
    with TemporaryDirectory() as temporary:
        engine = compile_archive(archive, Path(temporary))
        for cid in CASES:
            entry=hand["cases"][cid]
            baseline=parent/"forms/no_chart/packets"/(cid+".json")
            packet=read_json(baseline)
            if packet.pop("chart") is not None or packet["case_id"]!=cid:
                raise ValueError("Expected an uncharted case")
            ids=[q["item_id"] for q in packet["questions"]]
            cohort.append([cid,ids,canonical_hash(packet),file_hash(baseline)])
            if ids!=entry["item_ids"] or file_hash(baseline)!=entry["packet_file_sha256"]["no_chart"]:
                raise ValueError("Question packet differs from the manifest")
            birth=audit[cid]["birth"]
            local=datetime(*(birth[k] for k in ("year","month","day","hour","minute")))
            utc=datetime.fromisoformat(audit[cid]["utc"])
            offset=int((local-utc.replace(tzinfo=None))/timedelta(minutes=1))
            if offset not in (480,540) or birth["place"]!="香港" or birth["approximate"] is not False:
                raise ValueError("Unregistered civil reading")
            chart=project(run_engine(engine,local,offset,packet["gender"]),utc)
            packets[cid]=dict(**packet,chart=chart)
            chart_hashes[cid]=canonical_hash(chart)
    if canonical_hash(cohort)!=COHORT_SHA:
        raise ValueError("Shared no-chart cohort changed")
    folder=output/"packets"
    folder.mkdir(parents=True)
    digests={}
    for cid,packet in packets.items():
        path=folder/(cid+".json")
        write_json(path,packet)
        digests[cid]=file_hash(path)
    manifest=dict(schema="qizheng-moira/1",track=TRACK,source_archive_sha256=ARCHIVE_SHA,
                  shared_cohort_sha256=COHORT_SHA,case_ids=list(CASES),question_count=30,
                  chart_sha256=chart_hashes,packet_file_sha256=digests,first_case="C011")
    write_json(output/"manifest.json",manifest)
    return manifest


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-zip", required=True, type=Path)
    ap.add_argument("--matched-pack", required=True, type=Path)
    ap.add_argument("--output",required=True,type=Path)
    a=ap.parse_args()
    m=build(a.source_zip.resolve(),a.matched_pack,a.output)
    print(f"{len(m['case_ids'])} charts / {m['question_count']} questions, first: {m['first_case']}")


if __name__=="__main__":
    main()
