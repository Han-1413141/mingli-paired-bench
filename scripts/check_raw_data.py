"""Create or verify the SHA-256 inventory of data files shipped in data/raw."""
import argparse
import hashlib
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "data" / "raw"
MANIFEST = ROOT / "SHA256SUMS"


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory():
    entries = []
    for path in sorted(ROOT.rglob("*"), key=lambda p: p.relative_to(ROOT).as_posix()):
        if "__pycache__" in path.relative_to(ROOT).parts or path.suffix in {".pyc", ".pyo"}:
            continue
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link in the data release: {path.name}")
        if path.is_file() and path != MANIFEST:
            entries.append(f"{checksum(path)}  {path.relative_to(ROOT).as_posix()}\n")
    if not entries:
        raise ValueError("The data release is empty.")
    return "".join(entries).encode("utf-8"), len(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate the manifest for a new release.")
    args = parser.parse_args()
    data, count = inventory()
    if args.write:
        MANIFEST.write_bytes(data)
    elif not MANIFEST.exists() or MANIFEST.read_bytes() != data:
        sys.exit("Raw data differs from data/raw/SHA256SUMS (missing, changed or unlisted files).")
    print(f"{count} files {'listed' if args.write else 'verified'} in data/raw.")


if __name__ == "__main__":
    main()
