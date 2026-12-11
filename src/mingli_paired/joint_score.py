"""Score fixed groups of original contest questions, offline and independently of model outputs."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from math import prod
from pathlib import Path

from . import scoring
from .views import LETTERS, canonical_hash, labels, read_json, read_rows, unique_index, write_json

SEED = 20261211
LIMIT = Fraction(1, 10)
DEFAULT_PROTOCOL = Path("data/protocols/joint-guessing.json")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def partition(facts, subset, seed=SEED):
    """Maximize the number of groups; use a hash of the seed for deterministic ties."""
    chances = {q: Fraction(v["accepted_count"], v["option_count"]) for q, v in facts.items()}
    cases = {q: v["case_id"] for q, v in facts.items()}
    order = sorted(facts, key=lambda q: (-chances[q], canonical_hash([seed, subset, q]), q))
    require(order and all(0 < p <= 1 for p in chances.values()), "Invalid item chances")

    @lru_cache(None)
    def solve(remaining, triples):
        n = len(remaining)
        pairs = (n - 3 * triples) // 2
        if not remaining:
            return () if triples == 0 else None
        if pairs < 0 or max(Counter(cases[q] for q in remaining).values()) > pairs + triples:
            return None
        first, *others = remaining
        for size, available in ((2, pairs), (3, triples)):
            if available == 0:
                continue
            for partners in combinations(others, size - 1):
                group = (first, *partners)
                if len({cases[q] for q in group}) != size or prod(chances[q] for q in group) >= LIMIT:
                    continue
                tail = solve(tuple(q for q in others if q not in partners), triples - (size == 3))
                if tail is not None:
                    return (group,) + tail
        return None

    for triples in range(len(order) % 2, len(order) // 3 + 1, 2):
        result = solve(tuple(order), triples)
        if result is not None:
            return [{"group_id": f"{subset}-G{i:03d}", "item_ids": list(group),
                     "chance": str(prod(chances[q] for q in group))}
                    for i, group in enumerate(result, 1)]
    raise ValueError("No full partition with distinct cases and chances strictly below 1/10")


def question_digest(items):
    return canonical_hash([[q, r["case_id"], r["question"], r["options"]] for q, r in sorted(items.items())])


def key_digest(keys, ids):
    return canonical_hash([[q, sorted(scoring.accepted_values(keys[q]))] for q in sorted(ids)])


def build(root, data):
    items = unique_index(read_rows(root / "items.jsonl"), "item_id")
    keys = unique_index(read_rows(root / "keys.jsonl"), "item_id")
    tracks = read_json(data / "protocols/tracks.json")["tracks"]
    scopes = {name: record["item_ids"] for name, record in tracks.items()}
    scopes["contest2015"] = [q for q in scopes["human_paired100"] if items[q]["year"] == 2015]
    source = read_json(data / "indices/source_lock.json")["commit"]
    require(read_json(root / "summary.json")["source_commit"] == source, "Different source revision")
    facts, sets = {}, {}
    for q in sorted({q for ids in scopes.values() for q in ids}):
        row, accepted = items[q], scoring.accepted_values(keys[q])
        options = labels(row)
        require(accepted and len(set(accepted)) == len(accepted) and set(accepted) <= set(options),
                "Invalid accepted choices: " + q)
        facts[q] = dict(case_id=row["case_id"], option_count=len(options), accepted_count=len(accepted))
    for name, ids in scopes.items():
        require(len(set(ids)) == len(ids), "Duplicate item in subset")
        groups = partition({q: facts[q] for q in ids}, name)
        chances = [Fraction(g["chance"]) for g in groups]
        sets[name] = dict(groups=groups, item_count=len(ids), mean_chance=str(sum(chances) / len(groups)),
                          maximum_chance=str(max(chances)), expected_groups=str(sum(chances)),
                          question_sha256=question_digest({q: items[q] for q in ids}),
                          keys_sha256=key_digest(keys, ids))
    return dict(schema="mingli-paired-joint/1", seed=SEED, source_commit=source,
                comparison="strictly_less_than_1/10", items=facts, subsets=sets)


def verified_subset(protocol, subset):
    block = protocol["subsets"][subset]
    ids = [q for group in block["groups"] for q in group["item_ids"]]
    require(len(ids) == len(set(ids)) == block["item_count"], "Duplicate or missing grouped item")
    facts = {q: protocol["items"][q] for q in ids}
    require(protocol["schema"] == "mingli-paired-joint/1" and protocol["seed"] == SEED
            and block["groups"] == partition(facts, subset), "Group protocol changed")
    return block, set(ids)


def report(block, rows):
    scored = unique_index(rows, "item_id")
    ids = {q for group in block["groups"] for q in group["item_ids"]}
    require(ids <= scored.keys(), "Unscored planned items")
    group_hits = {g["group_id"]: all(scored[q]["hit"] for q in g["item_ids"]) for g in block["groups"]}
    answered = sum(all(scored[q]["status"] == "answered" for q in g["item_ids"]) for g in block["groups"])
    return dict(item_hits=sum(scored[q]["hit"] for q in ids), item_planned=len(ids),
                item_valid=sum(scored[q]["status"] == "answered" for q in ids),
                group_hits=sum(group_hits.values()), group_planned=len(group_hits),
                group_all_answered=answered, group_results=group_hits)


def score_form(protocol, subset, path, keys_path, answers_path):
    block, ids = verified_subset(protocol, subset)
    form = scoring.load_form(path)
    manifest = unique_index(form["items"], "item_id")
    require(ids <= manifest.keys(), "Form does not contain all grouped items")
    source_questions = {}
    seen_cases = {manifest[q]["case_id"] for q in ids}
    for cid in seen_cases:
        packet = read_json(path.parent / "packets" / (cid + ".json"))
        require(packet["case_id"] == cid and canonical_hash(packet) == form["packet_sha256"][cid],
                "Changed frozen packet")
        for question in packet["questions"]:
            q = question["item_id"]
            if q not in ids:
                continue
            mapping = manifest[q]["display_to_option_id"]
            require(q not in source_questions and manifest[q]["case_id"] == cid
                    and set(question["options"]) == set(mapping), "Invalid packet or option mapping")
            original = {mapping[letter].split(".")[1]: value for letter, value in question["options"].items()}
            source_questions[q] = dict(case_id=cid, question=question["question"], options=original)
    keys = unique_index(read_rows(keys_path), "item_id")
    require(question_digest(source_questions) == block["question_sha256"] and
            key_digest(keys, ids) == block["keys_sha256"], "Different original questions, order map or keys")
    rows = scoring.score_rows(form, keys, scoring.read_answers(answers_path, form))
    return dict(form_id=form["form_id"], answers_sha256=file_sha(answers_path), **report(block, rows))


def score_original(block, questions, keys, choices):
    """Adapters may only reuse identical original-order questions and the pinned keys."""
    selected = {q for group in block["groups"] for q in group["item_ids"]}
    require(question_digest({q: questions[q] for q in selected}) == block["question_sha256"]
            and key_digest(keys, selected) == block["keys_sha256"], "Different original questions or keys")
    rows = []
    for q in sorted(selected):
        choice = choices.get(q)
        valid = choice in questions[q]["options"]
        rows.append(dict(item_id=q, status="answered" if valid else "missing",
                         hit=valid and choice in scoring.accepted_values(keys[q])))
    return report(block, rows)


def replay_seal(protocol, subset, archive, sealed, keys_path):
    """Read first-pass receipts registered by the historical benchmark555 runner."""
    block, ids = verified_subset(protocol, subset)
    keys = unique_index(read_rows(keys_path), "item_id")
    base = archive / "retrospective_direct"
    registration = base / "registration.json"
    scope = archive / "registration/human100_scope_v2.json"
    manifest = archive / "public/manifest.json"
    batch = read_json(sealed / "human100.json")
    require(batch["all_terminal"] is True and batch["repetition"] == 1 and batch["arm"] == "self_cli"
            and file_sha(scope) == batch["human_scope_sha256"]
            and set(read_json(scope)["question_ids"]) >= ids, "Different historical scope")
    require(file_sha(manifest) == read_json(registration)["source_manifest_sha256"]
            == read_json(scope)["source_manifest_sha256"], "Changed source manifest")
    index = unique_index(read_json(manifest)["cases"], "case_id")
    cells = unique_index(batch["cells"], "case_id")
    require(cells.keys() == set(read_json(scope)["case_ids"]) == set(batch["case_ids"]), "Missing cases")
    registration_sha = file_sha(registration)
    source_questions, choices = {}, {}
    for cid, reference in cells.items():
        path = sealed / (cid + ".json")
        cell = read_json(path)
        require(file_sha(path) == reference["sha256"] and cell["case_id"] == cid
                and cell["registration_sha256"] == registration_sha == reference["registration_sha256"]
                and cell["status"] == reference["status"]
                and all(batch[k] == cell[k] for k in ("model", "effort", "arm", "repetition")),
                "Different sealed result or condition")
        original = archive / "public" / index[cid]["path"]
        require(file_sha(original) == index[cid]["sha256"], "Changed questions")
        rendered = unique_index(read_json(original)["questions"], "question_id")
        for q, row in rendered.items():
            require(q not in source_questions and list(row["options"]) == list(LETTERS[:len(row["options"])]),
                    "Duplicate item or non-original display order")
            source_questions[q] = dict(case_id=cid, question=row["question"], options=row["options"])
        suffix = "answer.json" if cell["status"] == "complete" else "failure.json"
        path = base / "runs" / batch["model"] / batch["arm"] / cid / suffix
        require(file_sha(path) == cell["source_sha256"], "Changed original receipt")
        if cell["status"] == "complete":
            answers = unique_index(cell["predictions"], "question_id")
            require(cell["predictions"] == read_json(path)["predictions"] and answers.keys() == rendered.keys(),
                    "Missing or conflicting predictions")
            choices.update({q: row["model_choice"] for q, row in answers.items()})
        else:
            require(cell["status"] == "failed_with_record" and not cell["predictions"], "Unhandled outcome")
    return dict(model=batch["model"], effort=batch["effort"], arm=batch["arm"],
                seal_sha256=file_sha(sealed / "human100.json"), **score_original(block, source_questions, keys, choices))


def replay_humans(protocol, root, award):
    import re

    block, ids = verified_subset(protocol, "contest2015")
    require(file_sha(award) == "0596464ebd898126774988522148ddac9fecae110943dcc8249e362fcf0bb2aa",
            "Different archived 2015 award notice")
    items = unique_index(read_rows(root / "items.jsonl"), "item_id")
    keys = unique_index(read_rows(root / "keys.jsonl"), "item_id")
    ordered = sorted(ids, key=lambda q: items[q]["question_no"])
    sequences = re.findall(r"^命([一二三四五六七])\s+([A-E](?:[ \t]+[A-E]){4})[ \t]+(\d+)",
                           award.read_text(encoding="utf-8-sig"), flags=re.M)
    require(len(sequences) == 35 and len(ordered) == 35, "Unexpected 2015 award layout")
    output = {}
    for i in range(5):
        choices, conflicts, official_total = {}, set(), 0
        for j, (case, letters, printed) in enumerate(sequences[i*7:(i+1)*7]):
            require(case == "一二三四五六七"[j], "Different case order")
            members = ordered[j*5:(j+1)*5]
            choices.update(zip(members, letters.split()))
            official_total += int(printed)
            if sum(choices[q] in scoring.accepted_values(keys[q]) for q in members) != int(printed):
                conflicts.update(members)
        raw = score_original(block, items, keys, choices)
        usable = [g for g in block["groups"] if conflicts.isdisjoint(g["item_ids"])]
        record = dict(official_raw_hits=official_total, consistent_items=len(ids - conflicts),
                      consistent_item_hits=sum(choices[q] in scoring.accepted_values(keys[q])
                                               for q in ids - conflicts),
                      group_planned=len(usable), group_hits=sum(raw["group_results"][g["group_id"]] for g in usable))
        if conflicts:
            record["conflict_case_ids"] = sorted({items[q]["case_id"] for q in conflicts})
            record["as_printed_choices_sensitivity"] = {k: raw[k] for k in ("item_hits","group_hits","group_planned")}
        output[f"R{i+1:02d}"] = record
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    freeze = commands.add_parser("freeze")
    freeze.add_argument("--root", required=True, type=Path)
    freeze.add_argument("--data", type=Path, default=Path("data"))
    freeze.add_argument("--out", required=True, type=Path)
    score = commands.add_parser("score")
    score.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    score.add_argument("--subset", required=True)
    for arg in ("form", "keys", "answers"):
        score.add_argument("--" + arg, type=Path, required=True)
    archived = commands.add_parser("replay-seal")
    archived.add_argument("--subset", required=True)
    for arg in ("archive", "sealed", "keys"):
        archived.add_argument("--" + arg, type=Path, required=True)
    humans = commands.add_parser("replay-2015")
    for arg in ("root", "award"):
        humans.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    if args.command == "freeze":
        write_json(args.out, build(args.root, args.data))
    elif args.command == "replay-2015":
        print(json.dumps(replay_humans(read_json(DEFAULT_PROTOCOL), args.root, args.award), indent=2))
    elif args.command == "replay-seal":
        print(json.dumps(replay_seal(read_json(DEFAULT_PROTOCOL), args.subset, args.archive, args.sealed, args.keys), indent=2))
    else:
        value = score_form(read_json(args.protocol), args.subset, args.form, args.keys, args.answers)
        print(json.dumps(dict(subset=args.subset, protocol_sha256=file_sha(args.protocol), **value), indent=2))


if __name__ == "__main__":
    main()
