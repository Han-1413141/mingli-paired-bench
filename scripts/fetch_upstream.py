"""Fetch the 17 pinned public transcription files and verify their Git blob IDs."""
import argparse
import hashlib
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "data/indices/source_lock.json"

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def fetch_one(task):
    out, commit, relative, expected = task
    if not re.fullmatch(r"data/[a-z0-9_]+\.json", relative):
        raise ValueError(f"Unexpected source file {relative}")
    destination = out / relative
    destination.parent.mkdir(exist_ok=True, parents=True)
    if destination.exists():
        if git_blob(destination.read_bytes()) == expected:
            return relative, "cached"
        raise ValueError(f"Existing file differs from the pinned release: {relative}")
    url = f"https://raw.githubusercontent.com/ChenJiangxi/BaziQA/{commit}/{relative}"
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent":"Mingli-Paired-Bench/0.1"}), timeout=45) as response:
                data = response.read()
            break
        except (OSError, URLError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    if git_blob(data) != expected:
        raise ValueError(f"Git blob verification failed: {relative}")
    temp = destination.with_suffix(f".{os.getpid()}.tmp")
    temp.write_bytes(data)
    temp.replace(destination)
    return relative, "downloaded"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Local upstream directory")
    args = parser.parse_args()
    lock = json.loads(LOCK.read_bytes())
    files = lock["git_blobs"]
    if lock["repository"] != "ChenJiangxi/BaziQA" or len(files) != 17:
        raise ValueError("Unexpected repository or file count")
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, status in pool.map(fetch_one, [(args.output,lock["commit"],name,sha) for name,sha in files.items()]):
            print(status, name)

if __name__ == "__main__":
    main()