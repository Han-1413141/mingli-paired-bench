"""Recompute private Moira natal charts and record historical clock diagnostics."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from mingli_paired.qizheng import ARCHIVE_SHA, compile_archive, file_hash, project, run_engine
from mingli_paired.views import canonical_hash, read_rows, write_json

PARENT = "archive-integers-v1.1/participant/no_chart/questions.jsonl"
CLOCKS = "archive-chinese-v1.1/private/time-audit.jsonl"
HUMAN = "human-design-v1/archive/participant/questions.jsonl"
HD_PRECISION = "human-design-v1/private/archive-precision-sensitivity.jsonl"
SLOTS = "thousand-exam-v1.1/slot-index.jsonl"
FILES = {
    PARENT:"9f53ffeac9ac34130aa2f09862dffb362aff06ee23e84d6b1d8711690978f96b",
    CLOCKS:"4a5e6f1c58744072f52118ed9dca914ddc662aac23a604999b0f7456356a84db",
    HUMAN:"5f5794c9915372b50da7d12ee8f2724d6dbb02651ed957ac23dc00b425560517",
    HD_PRECISION:"72cfefb58c4a712fab746bbcc819d93237bccf423a1578a4fc79249af217aefb",
    SLOTS:"81bad7bd783e024ce739717ee82570f2125e0ae063f3beabce231bc3d8fac8cc",
}


def save_rows(path,rows):
    with path.open("x",encoding="utf-8",newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n")


def time_parameters(clock):
    local=datetime.fromisoformat(clock["source_local"])
    utc=datetime.fromisoformat(clock["nominal_utc"]).replace(tzinfo=timezone.utc)
    seconds=clock["legal_offset_seconds"]
    if local != utc.replace(tzinfo=None)+timedelta(seconds=seconds):
        raise ValueError("Civil time and verified UT disagree")
    if local.second != 0 or local.microsecond != 0:
        raise ValueError("Source civil clock is not recorded to the minute")
    minutes=round(seconds/60)
    engine_utc=(local-timedelta(minutes=minutes)).replace(tzinfo=timezone.utc)
    return local,utc,minutes,engine_utc


def check_inputs(root):
    for name,expected in FILES.items():
        if file_hash(root/name)!=expected:
            raise ValueError("Changed registered file: "+name)
    parent,clocks,hd=[list(read_rows(root/f)) for f in (PARENT,CLOCKS,HUMAN)]
    ids=[q["item_id"] for q in parent]
    if len(ids)!=305 or len(set(ids))!=305 or [s["item_id"] for s in read_rows(root/SLOTS) if s["section"]=="archive"]!=ids:
        raise ValueError("Archive identifiers do not match the thousand-item form")
    if [c["item_id"] for c in clocks]!=ids or [{k:v for k,v in r.items() if k!="chart"} for r in hd]!=parent:
        raise ValueError("The human-design and clock files must describe the same items in the same order")
    return parent,clocks


def build(root,archive,out):
    parent,clocks=check_inputs(root)
    out = out.resolve()
    if out.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Keep historical chart data outside the public repository")
    if out.exists():
        raise FileExistsError(out)
    todo,excluded=[],[]
    for clock in clocks:
        local,utc,offset,approx=time_parameters(clock)
        if not (1901<=local.year<=2099 and abs(clock["latitude"])<=65):
            excluded.append(dict(item_id=clock["item_id"],reason="outside_registered_year_or_latitude"))
            continue
        todo.append((clock,local,utc,offset,approx))
    with TemporaryDirectory() as working:
        engine=compile_archive(archive.resolve(),Path(working))
        def prepare(entry):
            clock,local,utc,offset,engine_utc=entry
            native=run_engine(engine,local,offset,{"男":"male","女":"female"}[clock["sex_for_chart"]],
                              clock["longitude"],clock["latitude"])
            chart=project(native,engine_utc)
            diagnostics=dict(item_id=clock["item_id"], engine_minus_registered_ut_seconds=(engine_utc-utc).total_seconds(),
                             clock_class=clock["record_minute_class"],source_clock=local.isoformat(),
                             utc=utc.isoformat(),longitude=clock["longitude"],latitude=clock["latitude"],
                             mansion_starts=[v["longitude"] for v in native["mansions"]],
                             reference=canonical_hash(chart))
            return {"item_id": clock["item_id"], "chart": chart}, diagnostics
        with ThreadPoolExecutor(max_workers=2) as workers:
            results=list(workers.map(prepare,todo))
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temporary:
        stage = Path(temporary) / "pack"
        private = stage / "private"
        private.mkdir(parents=True)
        target = private / "qizheng-charts.jsonl"
        save_rows(target, (chart for chart, _ in results))
        save_rows(private / "time-audit.jsonl", (diag for _, diag in results))
        save_rows(private / "exclusions.jsonl", excluded)
        result = {
            "schema": "mingli-archive-qizheng-chart-audit/1",
            "source_records": len(parent),
            "charts": len(results),
            "excluded": len(excluded),
            "source_archive_sha256": ARCHIVE_SHA,
            "inputs_sha256": FILES,
            "charts_sha256": file_hash(target),
        }
        write_json(stage / "manifest.json", result)
        stage.rename(out)
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("local-root","source-zip","out"):
        cli.add_argument("--"+key,required=True,type=Path)
    args=cli.parse_args()
    print(json.dumps(build(args.local_root,args.source_zip,args.out),ensure_ascii=False))
