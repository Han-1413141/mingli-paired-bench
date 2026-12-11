"""Rebuild the French Academy and Olympic athletics evidence pools in a private directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

PROJECT=Path(__file__).resolve().parents[1]
MODULES=PROJECT/"scripts/archive_event_sources"
REGISTRY=PROJECT/"data/sources/archive-career-events.json"

def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def corpus_hash(folder):
    items=sorted(file_hash(path) for path in folder.glob("*.html"))
    return hashlib.sha256(("\n".join(items)+"\n").encode()).hexdigest()

def check_inputs(global_root,sources,lock):
    mismatches=[]
    for relative,expected in lock["file_sha256"].items():
        group,local=relative.split("/",1)
        path=(global_root if group=="global-deceased" else sources)/local
        if not path.is_file() or file_hash(path)!=expected:mismatches.append(relative)
    for folder,entry in lock["html_collections"].items():
        path=sources/folder
        if len(list(path.glob("*.html")))!=entry["html_files"] or corpus_hash(path)!=entry["sha256_of_sorted_file_digests"]:
            mismatches.append(folder)
    if mismatches:raise SystemExit("Frozen source mismatch: "+", ".join(mismatches))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--global-deceased",type=Path,required=True,help="Private birth and French death-register inputs")
    ap.add_argument("--sources",type=Path,required=True,help="Private archive of federation, Academy and Olympedia sources")
    ap.add_argument("--out",type=Path,required=True,help="New private output directory")
    args=ap.parse_args()
    root,sources,out=(p.resolve() for p in (args.global_deceased,args.sources,args.out))
    if any(p.is_relative_to(PROJECT) for p in (sources,out)) or out in (sources,root):
        ap.error("Choose a private source directory and a separate private output directory outside the public repository.")
    if out.exists() and any(out.iterdir()):ap.error("The output directory must be empty.")
    lock=json.loads(REGISTRY.read_bytes())
    check_inputs(root,sources,lock)
    out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,MINGLI_EVENTS_OUTPUT=str(out),MINGLI_EVENTS_SOURCES=str(sources),MINGLI_GLOBAL_DECEASED=str(root),PYTHONDONTWRITEBYTECODE="1")
    for script in ("build_academie","select_academie","build_athletics","select_athletics","sex_evidence"):
        subprocess.run([sys.executable,str(MODULES/(script+".py"))],env=env,cwd=out,check=True)
    for filename,record in lock["products"].items():
        path=out/filename
        rows=sum(1 for line in path.read_bytes().splitlines() if line)
        if rows!=record["rows"] or file_hash(path)!=record["sha256"]:raise SystemExit("Rebuilt data do not match release: "+filename)
    print("Rebuilt and verified four frozen event and sex files.")

if __name__=="__main__":
    main()
