"""Export de-identified BaziQA first answers from the two read-only stop archives."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verified_bytes(path, expected):
    raw = path.read_bytes()
    if sha(raw) != expected:
        raise ValueError(f"Archive hash differs for {path.name}")
    return raw


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def publish_options(base, key, final, expected):
    """Retain only a choice-only JSON object with the five sealed outcomes."""
    text = final.decode("utf-8")
    for start in re.finditer(r'\{\s*"answers"\s*:', text):
        try:
            obj, length = json.JSONDecoder().raw_decode(text[start.start():])
        except ValueError:
            continue
        block = text[start.start():start.start() + length]
        if not re.fullmatch(r'[\s\{\}\[\]",:1-5A-EXanswerid]+', block):
            continue
        if set(obj) != {"answers"} or not isinstance(obj["answers"], list):
            continue
        items = obj["answers"]
        if not all(isinstance(r, dict) and set(r) == {"id", "answer"}
                   and type(r["id"]) is int and 1 <= r["id"] <= 5
                   and isinstance(r["answer"], str) and re.fullmatch(r"[A-EX]", r["answer"])
                   for r in items):
            continue
        pairs = {r["id"]: r["answer"] for r in items}
        if len(items) != 5 or pairs != expected:
            continue
        offset = len(text[:start.start()].encode("utf-8"))
        raw = block.encode("utf-8")
        assert final[offset:offset + len(raw)] == raw
        path = Path("options") / key[0] / key[1] / (key[2] + ".json")
        (base / path).parent.mkdir(parents=True, exist_ok=True)
        (base / path).write_bytes(raw)
        return path.as_posix(), offset, len(raw), sha(raw)
    return "", "", "", ""


def export_section(base, name, records, evidence):
    root = base / name
    for bucket in ("received", "attempted-without-final", "not-dispatched"):
        rows = sorted(records[bucket], key=lambda r: (r["model"], r["condition"], r["question_id"]))
        write_rows(root / (bucket + ".csv"), rows)
    write_rows(root / "case-evidence.csv", sorted(evidence, key=lambda r: (r["model"], r["condition"], r["case_id"])))
    return {bucket: len(rows) for bucket, rows in records.items()}


def slots():
    return {key: [] for key in ("received", "attempted-without-final", "not-dispatched")}


def slot(key, effort, i, state, result, choice, hit, attempted):
    return dict(model=key[0], condition=key[1], effort=effort or "", case_id=key[2],
                year=i["year"], question_id=i["question_id"], attempt_number=1 if attempted else "",
                case_state=state, item_state=result, choice=choice or "",
                hit="" if hit is None else int(hit))


def evidence_row(key, state, receipt_type, receipt_sha, final, excerpt, audio=""):
    filename, offset, size, digest = excerpt
    return dict(model=key[0], condition=key[1], case_id=key[2], case_state=state,
                source_file=receipt_type, source_sha256=receipt_sha,
                final_text_sha256=sha(final) if final is not None else "",
                excerpt_file=filename, offset_utf8=offset, excerpt_bytes=size,
                excerpt_sha256=digest, final_audio_sha256=audio)


def export_text(src, report, base):
    provenance = json.loads(verified_bytes(src / "collection_provenance.json", report["collection_sha256"]))
    blind = json.loads(verified_bytes(src / "blind_packets.json", report["blind_packet_sha256"]))
    judgments = json.loads(verified_bytes(src / "independent-grader/anonymous_item_results.json",
                                          report["private_item_judgment_sha256"]))
    index = {(r["group"], r["question_id"]): r for r in judgments}
    by_group = {model["model"]: model for model in report["models"]}
    records, evidence = slots(), []
    for group, profile in provenance["groups"].items():
        model = profile["model"]
        summary = by_group[model]
        assert summary["arm"] == profile["arm"] and summary["effort"] == profile["effort"]
        sealed = {cell["case_id"]: cell for cell in blind["groups"][group]}
        for cell in profile["cells"]:
            case, state = cell["case_id"], cell["state"]
            key = model, profile["arm"], case
            ids = report["case_question_ids"][case]
            qrows = [index[group, q] for q in ids]
            sent = bool(cell["ledger_rounds"])
            received = state == "native_final"
            assert cell["state"] == sealed[case]["state"]
            assert all(r["case"] == case and r["unit_state"] == state and r["verified_final"] == received
                       and r["submitted"] == sent for r in qrows)
            bucket = "received" if received else ("attempted-without-final" if sent else "not-dispatched")
            for r in qrows:
                records[bucket].append(slot(key, profile["effort"], r, state, r["verdict"], r["choice"], r["hit"], sent))
            if not sent:
                continue
            source_name = "answer.json" if received else "failure.json"
            ref = cell["sources"][source_name]
            original = json.loads(verified_bytes(Path(ref["path"]), ref["sha256"]))
            final, excerpt = None, ("", "", "", "")
            if received:
                assert original["repetition"] == 1
                assert (original["model"], original["arm"], original["case_id"]) == key
                assert original["provider"]["answer"] == sealed[case]["terminal_text"]
                assert [(r["question_id"], r["model_choice"]) for r in original["predictions"]] == [
                    (r["question_id"], r["choice"]) for r in qrows]
                final = original["provider"]["answer"].encode("utf-8")
                excerpt = publish_options(base / "text", key, final, {i: r["choice"] for i, r in enumerate(qrows, 1)})
            evidence.append(evidence_row(key, state, source_name, ref["sha256"], final, excerpt))
    counts = export_section(base, "text", records, evidence)
    assert (counts["received"], counts["attempted-without-final"], counts["not-dispatched"]) == (115, 15, 2570)
    assert len(index) == 2700 and sum(r["hit"] for r in records["received"]) == 23
    return counts, len([e for e in evidence if e["excerpt_file"]])


def export_multimodal(src, report, base):
    hashes = report["archive_evidence"]
    mapping = json.loads(verified_bytes(src / "collector_only/group_mapping.json", hashes["sealed_mapping_sha256"]))
    blind = json.loads(verified_bytes(src / "blind_grader/sealed_choices.json", hashes["sealed_anonymous_choices_sha256"]))
    judged = json.loads(verified_bytes(src / "blind_grader/anonymous_item_judgments.json", hashes["anonymous_item_judgments_sha256"]))
    index = {(r["group"], r["question_id"]): r for r in judged}
    profiles = {p["group"]: p for p in mapping["groups"]}
    archives = {(c["group"], c["case"]): c for c in mapping["archive_index"]}
    records, evidence = slots(), []
    for cell in blind["units"]:
        group, case, state = cell["group"], cell["case"], cell["state"]
        profile = profiles[group]
        key = profile["model"], profile["arm"], case
        received = cell["final_text_received"]
        attempted = cell["claimed"]
        bucket = "received" if received else ("attempted-without-final" if attempted else "not-dispatched")
        expected = {}
        for q in cell["questions"]:
            r = index[group, q["question_id"]]
            assert (r["case"], r["case_state"], r["result"], r["choice"]) == (case, state, q["response_state"], q["choice"])
            choice = "X" if r["result"] == "explicit_X" else r["choice"]
            records[bucket].append(slot(key, None, r, state, r["result"], choice, r["hit"], attempted))
            expected[q["index"]] = choice
        if not attempted:
            continue
        archive = archives[group, case]
        assert (archive["model"], archive["arm"], archive["case"]) == key
        files = {f["path"]: f["sha256"] for f in archive["files"]}
        folder = Path(archive["archive"])
        verified_bytes(folder / "receipt.json", files["receipt.json"])
        audio = files.get("round-2.wav", "")
        final, excerpt = None, ("", "", "", "")
        if received:
            final = verified_bytes(folder / "round-2.txt", files["round-2.txt"])
            excerpt = publish_options(base / "multimodal", key, final, expected)
        evidence.append(evidence_row(key, state, "receipt.json", files["receipt.json"], final, excerpt, audio))
    counts = export_section(base, "multimodal", records, evidence)
    assert (counts["received"], counts["attempted-without-final"], counts["not-dispatched"]) == (75, 30, 1495)
    assert len(index) == 1600 and sum(r["hit"] for r in records["received"]) == 13
    assert Counter(r["item_state"] for r in records["received"]) == {
        "valid_choice": 63, "explicit_X": 2, "no_valid_choice_in_final": 10}
    return counts, len([e for e in evidence if e["excerpt_file"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text-archive", type=Path, required=True)
    parser.add_argument("--multimodal-archive", type=Path, required=True)
    repository = Path(__file__).resolve().parents[1]
    parser.add_argument("--output", type=Path, default=repository / "data/raw/extended-model-runs")
    args = parser.parse_args()
    sources = repository / "data/sources"
    for tag, exporter, path in (("text-models", export_text, args.text_archive),
                                ("multimodal", export_multimodal, args.multimodal_archive)):
        public = json.loads((sources / (tag + "-at-stop.json")).read_bytes())
        counts, excerpts = exporter(path, public, args.output)
        print(tag, counts, "option excerpts", excerpts)


if __name__ == "__main__":
    main()
