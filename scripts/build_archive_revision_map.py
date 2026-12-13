"""Verify the two retired forms by producing a private historical concordance."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def indexed(path):
    rows = [
        json.loads(line)
        for line in path.read_text("utf-8").splitlines()
        if line.strip()
    ]
    result = {row["item_id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"Duplicate IDs in {path}")
    return result


def fingerprint(row):
    return sha256(
        json.dumps(
            row,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
    ).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("old-exam", "new-exam", "old-archive", "new-archive", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        raise ValueError("Choose a new output directory")
    old = indexed(args.old_exam / "participant/questions.jsonl")
    new = indexed(args.new_exam / "participant/questions.jsonl")
    before = indexed(args.old_archive / "judge/evidence.jsonl")
    after = indexed(args.new_archive / "judge/evidence.jsonl")
    columns = indexed(args.new_archive / "slot-index.jsonl")

    def formkeys(root):
        return {
            **indexed(root / "judge/contest-key.jsonl"),
            **indexed(root / "judge/archive-key.jsonl"),
        }

    k0 = formkeys(args.old_exam)
    k1 = formkeys(args.new_exam)
    records = []
    for qid, r in new.items():
        original = columns.get(qid, {}).get("supersedes") or qid
        if original not in old:
            raise ValueError("No predecessor for this slot")
        left, right = old[original], r
        if original == qid:
            if left != right or k0[original] != k1[qid]:
                raise ValueError("One question ID now denotes a changed item or key")
            kind = "unchanged"
        else:
            same = before[original]["record"]["ogid"] == after[qid]["record"]["ogid"]
            kind = "same_person_different_event" if same else "different_person"
        row = dict(
            old_version="v1",
            old_item_id=original,
            new_version="v1.1",
            new_item_id=qid,
            relation=kind,
            paired_same_question=kind == "unchanged",
            old_prompt_sha256=fingerprint(left),
            new_prompt_sha256=fingerprint(right),
            old_key_sha256=fingerprint(k0[original]),
            new_key_sha256=fingerprint(k1[qid]),
        )
        records.append(row)
    if len(records) != len(old) or {r["old_item_id"] for r in records} != set(old):
        raise ValueError("Both forms must cover each slot once")
    args.out.mkdir(parents=True)
    dest = args.out / "concordance.private.jsonl"
    dest.write_bytes(
        "".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n"
            for r in records
        ).encode()
    )
    totals = Counter(r["relation"] for r in records)
    manifest = dict(
        schema="mingli-thousand-concordance/1",
        status="retired",
        old_form="v1",
        new_form="v1.1",
        slots=len(records),
        categories=dict(totals),
        historically_unchanged_rows=totals["unchanged"],
        per_row_digest="UTF-8 canonical JSON, sorted object keys, compact separators, no trailing newline",
        private_concordance_sha256=sha256(dest.read_bytes()).hexdigest(),
    )
    (args.out / "summary.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
