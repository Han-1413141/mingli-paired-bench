"""Read a local image-only four-choice paper with a separately transcribed positional key."""
import hashlib
import json
from pathlib import Path
import re


def png_digest(path):
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(f"Expected a PNG asset: {path}")
    return hashlib.sha256(data).hexdigest()


def image_position_bundle(base, cfg):
    stream = base / "candidate/items.json"
    paper = json.loads(stream.read_bytes())
    keys = json.loads((base / "judge/key.json").read_bytes())
    if not isinstance(keys, dict) or len(keys) != len(paper):
        raise ValueError("Image paper and transcribed keys have different sizes")
    positions, cases, records = [], {}, []
    for entry in paper:
        item, case = entry["item_id"], entry["case_id"]
        if not all(isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_-]+", v) for v in (item, case)):
            raise ValueError("Invalid image asset identifier")
        chart = f"charts/{case}.png"
        question = f"questions/{item}.png"
        if entry["chart"] != chart or entry["question"] != question:
            raise ValueError(f"Image paths do not match the case and item: {item}")
        if case not in cases:
            cases[case] = {"case_id": case}
            png_digest(stream.parent / chart)
        digest = png_digest(stream.parent / question)
        position = keys.get(item, {}).get("correct_position")
        if type(position) is not int or position not in (1, 2, 3, 4):
            raise ValueError(f"Missing or invalid position for {item}")
        positions.append([item, position])
        records.append(dict(item_id=item, case_id=case, response_format="image_four_positions",
                            image_digest=digest, prior_item_id=entry.get("prior_item_id")))
    case_for = {r["item_id"]: r["case_id"] for r in records}
    for record in records:
        prior = record["prior_item_id"]
        if prior is not None and (prior == record["item_id"] or case_for.get(prior) != record["case_id"]):
            raise ValueError(f"Invalid prior item in {record['item_id']}")
    fingerprint = hashlib.sha256(json.dumps(sorted(positions), separators=(",", ":")).encode()).hexdigest()
    if cfg.get("position_key_sha256") and cfg["position_key_sha256"] != fingerprint:
        raise ValueError("Transcribed positions differ from the recorded key fingerprint")
    return stream, cases, records, keys
