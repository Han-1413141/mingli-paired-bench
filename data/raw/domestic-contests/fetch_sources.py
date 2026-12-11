"""Download a named original into an explicit local directory and verify its recorded bytes."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

def main():
    base = Path(__file__).resolve().parent
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--source", action="append", required=True, help="source_id, repeat for multiple pages")
    args.add_argument("--out", type=Path, required=True, help="directory in which to save verified originals")
    options = args.parse_args()
    manifest = json.loads((base / "source-files.json").read_text(encoding="utf-8"))
    originals = {row["source_id"]: row for row in manifest["sources"]}
    unknown = set(options.source) - originals.keys()
    if unknown:
        args.error("Unknown source IDs: " + ", ".join(sorted(unknown)))
    options.out.mkdir(parents=True, exist_ok=True)
    failures = 0
    for source_id in dict.fromkeys(options.source):
        entry = originals[source_id]
        suffix = ".jpg" if entry["response_type"] == "jpeg" else ".html"
        path = options.out / (source_id + suffix)
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"]:
                print(source_id, "local file already verified")
                continue
            print(source_id, "destination exists with a different hash", file=sys.stderr)
            failures += 1
            continue
        try:
            request = Request(entry["download_url"], headers={"User-Agent": "domestic-contest-evidence/1"})
            # requests can use the configured platform proxy/certificate bundle.
            try:
                import requests
            except ImportError:
                with urlopen(request, timeout=25) as response:
                    data = response.read(12_000_001)
            else:
                with requests.get(entry["download_url"], timeout=(10, 25), stream=True,
                                  headers={"User-Agent": "domestic-contest-evidence/1"}) as response:
                    response.raise_for_status()
                    response.raw.decode_content = True
                    data = response.raw.read(12_000_001)
            actual = hashlib.sha256(data).hexdigest()
            if len(data) != entry["size_bytes"] or actual != entry["sha256"]:
                raise ValueError(f"received {len(data)} bytes, SHA-256 {actual}; differs from archived response")
            with path.open("xb") as destination:
                destination.write(data)
            print(source_id, "verified", path)
        except (OSError, ValueError) as error:
            print(source_id, error, file=sys.stderr)
            failures += 1
    return int(failures > 0)

if __name__ == "__main__":
    raise SystemExit(main())
