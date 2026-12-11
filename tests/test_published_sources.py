"""Check byte-for-byte copies of primary sources using only the public checkout."""

import hashlib
import json
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / "data"


def test_fatesign_distributed_files_match_upstream_git_objects():
    chart_data = DATA / "ai-chart-comparison"
    manifest = json.loads((chart_data / "source-manifest.json").read_bytes())
    source_dir = chart_data / f"fatesign-{manifest['case_dataset_version']}"
    copies = {
        name: record for name, record in manifest["upstream_files"].items()
        if record["copied_verbatim"]
    }
    assert {path.name for path in source_dir.iterdir() if path.is_file()} == set(copies)
    for name, record in copies.items():
        content = (source_dir / name).read_bytes()
        assert len(content) == record["bytes"], name
        assert hashlib.sha256(content).hexdigest() == record["sha256"], name
        header = f"blob {len(content)}\0".encode("ascii")
        assert hashlib.sha1(header + content).hexdigest() == record["git_blob_sha1"], name


def test_published_champion_snapshots_match_declared_hashes():
    manifests = list((DATA / "step-champion").glob("*/SHA256.json"))
    assert manifests, "No public champion snapshot was found"
    for manifest_path in manifests:
        files = json.loads(manifest_path.read_bytes())
        actual_names = {path.name for path in manifest_path.parent.iterdir() if path.is_file()}
        assert set(files) == actual_names - {manifest_path.name}, manifest_path
        for name, expected in files.items():
            path = manifest_path.parent / name
            assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, path
