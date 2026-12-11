"""Rebuild and score the 2023 ISZN paper. No model calls are made."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import tempfile
from pathlib import Path
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "data/sources/iszn-evidence.json"
ITEM_IDS = tuple(f"ISZN23-Q{number:02}" for number in range(1, 41))


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_pairs)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def check_positions(values, *, complete):
    if not isinstance(values, dict):
        raise ValueError("Expected a JSON object keyed by item ID")
    unknown = values.keys() - set(ITEM_IDS)
    if unknown:
        raise ValueError(f"Unknown item IDs: {sorted(unknown)}")
    if complete and set(values) != set(ITEM_IDS):
        raise ValueError("The judge key must contain all 40 items")
    for item_id, position in values.items():
        if position is None and not complete:
            continue
        if type(position) is not int or not 1 <= position <= 4:
            raise ValueError(f"{item_id}: expected an integer position from 1 to 4")


def verify_key(positions, fingerprint):
    check_positions(positions, complete=True)
    canonical = json.dumps(sorted(positions.items()), separators=(",", ":"))
    if hashlib.sha256(canonical.encode("utf-8")).hexdigest() != fingerprint:
        raise ValueError("The full key differs from the verified transcription")


def position_from_strip(strip):
    """Read the printed A–D glyph in this edition's fixed layout."""
    from PIL import Image, ImageDraw, ImageOps

    # Isolate the letter to the right of the Chinese answer label and colon.
    ink = strip.convert("L").crop((69, 0, 100, strip.height)).point(lambda p: 255 if p < 145 else 0)
    bbox = ink.getbbox()
    if bbox is None:
        raise ValueError("Empty answer glyph")
    glyph = ink.crop(bbox)
    if not (8 <= glyph.width <= 15 and 12 <= glyph.height <= 17):
        raise ValueError("Unexpected answer glyph size")
    mask = ImageOps.expand(glyph, border=1, fill=0)
    ImageDraw.floodfill(mask, (0, 0), 128)
    holes = 0
    for y in range(mask.height):
        for x in range(mask.width):
            if mask.getpixel((x, y)) == 0:
                holes += 1
                ImageDraw.floodfill(mask, (x, y), 128)
    if holes == 0:
        return 3  # C
    if holes == 2:
        return 2  # B
    if holes == 1:
        # A has a narrow top; D has a black stroke in the upper left.
        return 1 if glyph.crop((0, 0, 3, 3)).getbbox() is None else 4
    raise ValueError("Unrecognized answer glyph")


def load_source(asset, cache, offline):
    cached = cache / f"p{asset['page']:02}.jpg" if cache else None
    if cached is not None and cached.is_file():
        raw = cached.read_bytes()
    elif offline:
        raise ValueError(f"Missing cached file p{asset['page']:02}.jpg")
    else:
        with urlopen(asset["url"], timeout=30) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != asset["sha256"]:
        raise ValueError(f"Source hash mismatch on image {asset['page']}")
    return raw


def build(output, cache, offline):
    from PIL import Image

    output = output.resolve()
    if output == ROOT or ROOT in output.parents or output.exists():
        raise ValueError("Choose a new local directory outside the repository")
    if offline and cache is None:
        raise ValueError("--offline requires --source-cache")
    source = read_json(EVIDENCE)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        stage = Path(work) / "build"
        candidate = stage / "candidate"
        judge = stage / "judge"
        for folder in [candidate / "charts", candidate / "questions", judge / "answer-strips"]:
            folder.mkdir(parents=True)
        records = []
        key = {}
        chart_pixels = {}
        for asset in source["images"]:
            if asset["kind"] != "solution":
                continue
            raw = load_source(asset, cache, offline)
            with Image.open(io.BytesIO(raw)) as image:
                if list(image.size) != asset["dimensions"]:
                    raise ValueError(f"Unexpected dimensions on image {asset['page']}")
                for item in source["items"]:
                    if item["asset"] != asset["page"]:
                        continue
                    chart_id, item_id = item["case_id"], item["item_id"]
                    chart = image.crop(source["chart_bbox_px"])
                    chart_file = candidate / "charts" / f"{chart_id}.png"
                    digest = hashlib.sha256(chart.tobytes()).digest()
                    if chart_id not in chart_pixels:
                        chart.save(chart_file)
                        chart_pixels[chart_id] = digest
                    elif chart_pixels[chart_id] != digest:
                        raise ValueError(f"Published chart changed within {chart_id}")
                    image.crop(item["prompt_bbox_px"]).save(candidate / "questions" / f"{item_id}.png")
                    strip = image.crop(item["key_line_bbox_px"])
                    strip.save(judge / "answer-strips" / f"{item_id}.png")
                    if item_id in key:
                        raise ValueError(f"Duplicate indexed item: {item_id}")
                    key[item_id] = position_from_strip(strip)
                    records.append({
                        "item_id": item_id, "case_id": chart_id, "chart": f"charts/{chart_id}.png",
                        "question": f"questions/{item_id}.png", "prior_item_id": item["explicitly_follows"],
                    })
        verify_key(key, source["key_commitment"]["sha256"])
        if len(chart_pixels) != source["cases"]:
            raise ValueError("Chart count differs from the evidence index")
        write_json(candidate / "items.json", records)
        write_json(judge / "key.json", {item: {"correct_position": pos} for item, pos in key.items()})
        write_json(judge / "standings.json", source["human"])
        stage.rename(output)
    return {"cases": len(chart_pixels), "items": len(records), "verified_local_key": True}


def score(key_path, predictions_path):
    entries = read_json(key_path)
    if not isinstance(entries, dict) or any(not isinstance(entry, dict) or "correct_position" not in entry
                                            for entry in entries.values()):
        raise ValueError("Expected a local judge key with correct_position per item")
    key = {item: entry["correct_position"] for item, entry in entries.items()}
    predictions = read_json(predictions_path)
    verify_key(key, read_json(EVIDENCE)["key_commitment"]["sha256"])
    check_positions(predictions, complete=False)
    correct = sum(predictions.get(item) == key[item] for item in ITEM_IDS)
    answered = sum(value is not None for value in predictions.values())
    return {"planned": len(ITEM_IDS), "answered": answered, "correct": correct,
            "wrong": answered - correct, "explicit_null": sum(v is None for v in predictions.values()),
            "missing": len(ITEM_IDS) - len(predictions), "accuracy_all": correct / len(ITEM_IDS)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    builder = actions.add_parser("build", help="Rebuild private question images, charts and judge key")
    builder.add_argument("--out", type=Path, required=True)
    builder.add_argument("--source-cache", type=Path, help="Read p03.jpg through p26.jpg if present")
    builder.add_argument("--offline", action="store_true")
    scorer = actions.add_parser("score", help="Use verified local key and a JSON object of answer positions")
    scorer.add_argument("--key", type=Path, required=True)
    scorer.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "build":
            result = build(args.out, args.source_cache, args.offline)
        else:
            result = score(args.key, args.predictions)
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
