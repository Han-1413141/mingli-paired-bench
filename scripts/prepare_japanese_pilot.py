"""Prepare two frozen C011 request bodies using the original offline formatter."""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from mingli_paired.views import read_json, write_json

BASE_SHA = "adad4cd947007bd3a9d1a39afaf8d1440beedd6582b9b8373e61be5306976539"
FORMATTER_SHA = "a3abaaefba4b938b53db68e66ad11a155e80b2eb40de6c5b2ed4e7fe20834ceb"
TRACKS = ("kyusei_kigaku", "sukuyo_honmei")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare(pack, migration, out):
    if out.exists():
        raise FileExistsError(out)
    no_chart = migration / "packets/no_chart/C011.json"
    formatter = migration / "migration_common.py"
    if digest(no_chart) != BASE_SHA or digest(formatter) != FORMATTER_SHA:
        raise ValueError(
            "Inputs differ from the registered benchmark formatter or anonymous C011"
        )
    spec = spec_from_file_location("frozen_migration_common", formatter)
    common = module_from_spec(spec)
    spec.loader.exec_module(common)
    base = read_json(no_chart)
    handoff = read_json(pack / "handoff.json")
    pilot = dict(
        case_ids=["C011"],
        model=common.MODEL,
        effort=common.EFFORT,
        max_independent_case_submissions_per_track=1,
        source_handoff_sha256=digest(pack / "handoff.json"),
        baseline_packet_sha256=BASE_SHA,
        formatter_sha256=FORMATTER_SHA,
        tracks={},
    )
    with TemporaryDirectory(dir=out.parent) as temporary:
        stage = Path(temporary) / "pilot"
        for track in TRACKS:
            src = pack / "forms" / track / "packets/C011.json"
            case = handoff["hong_kong"][track]["C011"]
            if digest(src) != case["packet_sha256"]:
                raise ValueError("Registered Japanese case changed")
            original = read_json(src)
            original.pop("case_id")
            chart = original.pop("chart")
            if [q["item_id"] for q in original["questions"]] != [
                f"Q{i:03}" for i in range(45, 50)
            ]:
                raise ValueError("Unexpected original C011 numbering")
            for i, q in enumerate(original["questions"], 1):
                q["item_id"] = str(i)
            if dict(**original, chart=None) != base:
                raise ValueError("Japanese view differs from the anonymous baseline")
            folder = stage / track
            folder.mkdir(parents=True)
            packet = {**base, "chart": chart}
            packet_file = folder / "packet.json"
            request = folder / "request.json"
            packet_file.write_bytes(common.pack(packet))
            request.write_bytes(common.body(packet))
            body = read_json(request)
            if (
                body["model"] != "gpt-6.2-astra"
                or body["reasoning"] != {"effort": "max"}
                or body["tools"]
                or json.loads(body["input"][0]["content"]) != packet
            ):
                raise ValueError("Unexpected original request format")
            pilot["tracks"][track] = dict(
                packet_sha256=digest(packet_file),
                body_sha256=digest(request),
                item_ids=[str(i) for i in range(1, 6)],
            )
        write_json(stage / "handoff.json", pilot)
        stage.rename(out)
    return pilot


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("pack", "migration", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.pack, args.migration, args.out), ensure_ascii=False))
