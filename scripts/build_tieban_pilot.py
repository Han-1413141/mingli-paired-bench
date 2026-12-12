"""Local-only forum birth pilot. Nothing here is an independent divination benchmark."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))
from mingli_paired.atlas_build import write
from mingli_paired.atlas_eval import (checked_replies, consistency, read_index, read_strict,
                                     score_task, strict_json, summary)
from mingli_paired.atlas_methods import check
from mingli_paired.atlas_reference import choice_baseline
from mingli_paired.views import canonical_hash, unique_index


SOURCE_DIGESTS = {
    "_private/evidence.json": "6607221debfed99c96703aa02ca9c3f80f62afcbbd19813867793b40ef54acd4",
    "_private/keys.json": "7b7afbddfad093562e817ff8915222de09ba2361e85d9b72019fa39460c245c5",
    "_private/supplementary_keys.json": "e5dc504231efb4fea13edb25dc360fdc5ddd05b45c5c7000015d92662957e966",
    "cases.json": "2fff3e3f8d5e7969f447ef2b02c3e1ba86d848793e3cf42291dade37130d0c75",
    "rights.json": "f8b1077a78a78585e44f6ab7f8181403030fe94a5d337078ed054b37e3bea0fd",
    "sources.json": "ff597d0e1eafac0a047f46250bbb50199f701a1ccd03a031ce0301ff1c92b9ca",
    "supplementary_cases.json": "f33771a6ef6c3411c160d7ad2f0d8db49d0d0d180ad8fa191ba1917a7e895e11",
}
STRATA = {"六亲信息披露后的另问": "followup", "核对前的首问": "initial", "时柱争议": "hour_disputed"}
TRACKS = ("no_chart", "four_pillars")
PROMPT = ("只根据本题提供的资料，判断当事人后来在原帖中报告的情况。不要联网、检索原帖或使用工具。"
          "只交一个 JSON 对象，唯一字段 answer，取一个选项字母，弃答填 X。")


def source(root):
    for rel, expected in SOURCE_DIGESTS.items():
        check(hashlib.sha256((root / rel).read_bytes()).hexdigest() == expected, f"Changed source: {rel}")
    records = read_strict(root / "cases.json") + read_strict(root / "supplementary_cases.json")
    rows = unique_index(records, "case_id")
    evidence = unique_index(read_strict(root / "_private/evidence.json"), "case_id")
    sources = unique_index(read_strict(root / "sources.json")["sources"], "case_id")
    keys = read_strict(root / "_private/keys.json")
    extra = read_strict(root / "_private/supplementary_keys.json")
    check(not keys.keys() & extra.keys(), "Duplicated key across source pools")
    keys.update(extra)
    check(rows.keys() == evidence.keys() == sources.keys() == keys.keys() and len(rows) == 8,
          "Source handoff incomplete")
    check(len({v["url"] for v in sources.values()}) == len(rows), "Same originating thread twice")
    for cid, row in rows.items():
        chart = row["chart"]
        ev = evidence[cid]
        check(set(chart["pillars"]) == {"year", "month", "day", "hour"}, "Missing pillars")
        check(ev["source_id"] == sources[cid]["id"] and ev["question_locator"] and ev["reply_locator"]
              and ev["reply_excerpt"] and ev["question_locator"] != ev["reply_locator"],
              f"Unlinked answer for {cid}")
        check(keys[cid] in row["options"] and ev["category"] in STRATA, "Invalid target or stratum")
        check(list(row["options"]) == list("ABCD"[:len(row["options"])]), "Noncanonical option labels")
        check(len(set(row["options"].values())) == len(row["options"]) >= 2, "Repeated option text")
        row["stratum"] = STRATA[ev["category"]]
        row["context_conflict"] = cid == "F32TB006"
    return rows, {cid: {letter} for cid, letter in keys.items()}


def compare_birth_pillars(matrix, rows):
    _, references = read_index(matrix)
    prior, seen = set(), set()
    check(not {r["case_id"] for r in references} & rows.keys(), "ID shared with primary matrix")
    for ref in references:
        if "bazi" in ref["charts_sha256"]:
            birth = read_strict(matrix / "private" / (ref["case_id"] + ".json"))["charts"]["bazi"]
            check(canonical_hash(birth) == ref["charts_sha256"]["bazi"], "Changed prior pillars")
            prior.add(canonical_hash(birth["四柱"]))
    for row in rows.values():
        signature = canonical_hash(row["chart"]["pillars"])
        check(signature not in prior and signature not in seen, "Review shared pillar tuple before enrolling")
        seen.add(signature)
    return len(prior)


def make_plan(rows):
    units, prompts = [], {}
    for cid, row in rows.items():
        source_chart = row["chart"]
        options = row["options"]
        labels = list(options)
        for rotation in range(len(labels)):
            mapping = dict(zip(labels, labels[rotation:] + labels[:rotation], strict=True))
            body = dict(gender=source_chart["gender"], known_before_question=source_chart["known_before_question"],
                        question=row["question"], options={k: options[v] for k, v in mapping.items()})
            for track in TRACKS:
                chart = source_chart["pillars"] if track == "four_pillars" else None
                payload = {"system": PROMPT, "user": {**body, "chart": chart}}
                digest = canonical_hash(payload)
                unit = canonical_hash(["forum-v1", cid, rotation, track, digest])[:24]
                prompts[unit] = payload
                units.append(dict(unit=unit, case=cid, kind="choice", group=cid, track=track,
                                  form=rotation, stratum=row["stratum"], evidence="self_report",
                                  context_conflict=row["context_conflict"], common_sha256=canonical_hash(body),
                                  precision="disputed" if row["stratum"] == "hour_disputed" else "as_reported",
                                  payload_sha256=digest,
                                  response_map={"answer": dict(id=cid, canonical=mapping, locked=False)}))
    check(len(set(r["payload_sha256"] for r in units)) == len(prompts) == len(units),
          "Repeated test input")
    return dict(schema="paired-forum/1", units=units), prompts


def evaluate(plan, replies, answers):
    index = checked_replies(plan, replies)
    details, result = [], {}
    for stratum in [*STRATA.values(), "initial_no_conflict"]:
        tasks = [u for u in plan["units"] if u["stratum"] == stratum]
        if stratum == "initial_no_conflict":
            tasks = [u for u in plan["units"] if u["stratum"] == "initial" and not u["context_conflict"]]
        maps = {u["case"]: u["response_map"]["answer"]["canonical"] for u in tasks if u["form"] == 0}
        section = dict(chance=choice_baseline(maps, answers))
        for track in TRACKS:
            scored = [r for t in tasks if t["track"] == track
                      for r in score_task(t, index.get(t["unit"]), answers)]
            if stratum != "initial_no_conflict":
                details.extend(scored)
            section[track] = dict(original=summary([r for r in scored if not r["form"]]),
                                  rotations=consistency(scored))
        result[stratum] = section
    return dict(schema="paired-forum/1", role="exploratory", by_stratum=result), details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "score"))
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--matrix", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--responses", type=Path)
    args = parser.parse_args()
    check(not args.out.resolve().is_relative_to(PROJECT) and
          not args.out.resolve().is_relative_to(args.source.resolve()), "Write to a new private directory")
    rows, keys = source(args.source)
    count = compare_birth_pillars(args.matrix, rows)
    plan, prompts = make_plan(rows)
    manifest = dict(role="exploratory", plan_sha256=canonical_hash(plan),
                    source_sha256=canonical_hash(SOURCE_DIGESTS), subjects=len(rows),
                    prior_pillar_tuples=count, units=len(prompts),
                    strata=dict(Counter(r["stratum"] for r in rows.values())))
    if args.action == "prepare":
        args.out.mkdir(parents=True, exist_ok=False)
        for uid, payload in sorted(prompts.items()):
            write(args.out / "participant" / (uid + ".json"), payload)
        write(args.out / "organizer/plan.json", plan)
        write(args.out / "manifest.json", manifest)
        print(json.dumps(manifest, ensure_ascii=False))
        return
    if not args.bundle or not args.responses:
        parser.error("Scoring requires --bundle and --responses")
    check(read_strict(args.bundle / "manifest.json") == manifest and
          read_strict(args.bundle / "organizer/plan.json") == plan, "Pilot commitments changed")
    sent = args.bundle / "participant"
    check(set(f.name for f in sent.iterdir()) == {uid + ".json" for uid in prompts} and
          all(read_strict(sent / (uid + ".json")) == body for uid, body in prompts.items()), "Changed inputs")
    replies = [strict_json(s) for s in args.responses.read_text("utf-8-sig").splitlines() if s.strip()]
    result, details = evaluate(plan, replies, keys)
    args.out.mkdir(parents=True, exist_ok=False)
    write(args.out / "report.json", result)
    write(args.out / "items.jsonl", details, lines=True)


if __name__ == "__main__":
    main()
