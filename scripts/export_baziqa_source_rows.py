"""Export the pinned BaziQA score data, or score the distributed files offline."""
import argparse
from collections import defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw/baziqa"
PRED_DIR = "results/v2.3.0/preds"
ANONYMOUS = re.compile(r"P[0-9]+-Q[0-9]+")
ARMS = ("gpt6_bazi_thick", "gpt6_bazi_thin", "gpt6_combined", "gpt6_ziwei_thick",
        "gpt6_ziwei_thin", "kimi_k31pro_bazi_thick", "kimi_k31pro_combined",
        "opus55_baseline", "opus55_bazi_thick", "opus55_combined",
        "opus55_ziwei_halfthick", "opus55_ziwei_thick")
EDITION_FIELDS = ("contest_id", "current_year", "edition", "title", "total_questions",
                  "num_charts", "answer_source", "sources")
COPIES = ("LICENSE", "tools/make_champion_chart.py")

def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])

def digest(data):
    return hashlib.sha256(data).hexdigest()

def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()

def rows(data):
    return [json.loads(line) for line in data.splitlines()]

def pack(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode()

def packed_rows(values):
    return b"".join(pack(value) for value in values)

def export(repo, out):
    lock = json.loads((ROOT / "data/indices/source_lock.json").read_bytes())
    commit, tag = lock["commit"], lock["tag_commit"]
    indices = rows((ROOT / "data/indices/items.jsonl").read_bytes())
    indexed = {(i["year"], i["question_no"]): i for i in indices}
    manifest = {"repository": lock["repository"], "commit": commit, "tag_commit": tag,
                "years": [], "predictions": [], "trees": {}, "verbatim_files": {}, "outputs": {}}

    def put(path, content):
        dest = out / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        manifest["outputs"][path] = digest(content)

    def src(path):
        return git(repo, "cat-file", "blob", f"{commit}:{path}")

    def identity(content):
        return {"git_blob": blob(content), "sha256": digest(content), "bytes": len(content)}

    for path in COPIES:
        content = src(path)
        put("upstream/" + path, content)
        manifest["verbatim_files"][path] = identity(content)
    for path in ("charts", "results/v2.3.0/inputs", PRED_DIR):
        manifest["trees"][path] = git(repo, "rev-parse", f"{commit}:{path}").decode().strip()

    keys, mapping, editions = [], {}, []
    for path, expected in sorted(lock["git_blobs"].items(), key=lambda pair: pair[0][-9:]):
        content = src(path)
        tag_blob = git(repo, "rev-parse", f"{tag}:{path}").decode().strip()
        if blob(content) != expected or tag_blob != expected:
            raise ValueError(f"Year file does not match both pinned versions: {path}")
        header, *cases = json.loads(content)
        year = int(header["current_year"])
        editions.append({name: header[name] for name in EDITION_FIELDS})
        manifest["years"].append({"year": year, "source": path, **identity(content),
                                  "url": f"https://raw.githubusercontent.com/{lock['repository']}/{commit}/{path}"})
        for case in cases:
            for question in case["questions"]:
                position = question["question_no"]
                idx = indexed[year, position]
                qid = question["question_id"]
                if qid in mapping or len(question["options"]) != idx["option_count"]:
                    raise ValueError(f"Duplicate or inconsistent question at {year}/{position}")
                mapping[qid] = idx["item_id"]
                key = {"item_id": idx["item_id"], "case_id": idx["case_id"],
                       "source_coordinate": idx["source_coordinate"], "year": year,
                       "question_no": position, "answer": question["answer"],
                       "answer_source": header["answer_source"], "champion100": idx["champion100"]}
                if "accepted_answers" in question:
                    key["accepted_answers"] = question["accepted_answers"]
                if ANONYMOUS.fullmatch(qid):
                    key["source_question_id"] = qid
                if not all(re.fullmatch("[A-E]", letter) for letter in
                           [key["answer"], *key.get("accepted_answers", [])]):
                    raise ValueError(f"Unexpected reference option at {year}/{position}")
                keys.append(key)
    if len(mapping) != 555 or set(mapping.values()) != {i["item_id"] for i in indices}:
        raise ValueError("Annual files and question index disagree")
    put("editions.jsonl", packed_rows(editions))
    put("reference_options.jsonl", packed_rows(sorted(keys, key=lambda i: i["item_id"])))
    primary_responses = {}
    for arm in ARMS:
        path = f"{PRED_DIR}/{arm}.jsonl"
        content = src(path)
        verbatim, projected, seen = [], [], set()
        for line in content.splitlines(keepends=True):
            pred = json.loads(line)
            if set(pred) != {"question_id", "run", "answer", "model"}:
                raise ValueError(f"Unexpected upstream fields in {arm}")
            qid = pred["question_id"]
            run, model, answer = pred["run"], pred["model"], pred["answer"]
            if run not in (1, 2, 3) or model not in {"gpt-6-astra", "claude-opus-5-5", "k3.1-pro"}:
                raise ValueError(f"Unexpected run or model in {arm}")
            if answer not in {"", "A", "B", "C", "D", "E"} or (qid, run) in seen:
                raise ValueError(f"Unexpected or duplicate prediction in {arm}")
            seen.add((qid, run))
            projected.append({"item_id": mapping[qid], "run": run, "answer": answer, "model": model})
            if arm == "gpt6_bazi_thick":
                primary_responses[mapping[qid], run] = answer
            if ANONYMOUS.fullmatch(qid):
                verbatim.append(line)
        if len(seen) != len(mapping) * 3:
            raise ValueError(f"Incomplete prediction file: {arm}")
        put(f"predictions/{arm}.jsonl", packed_rows(projected))
        put(f"verbatim_rows/{arm}.jsonl", b"".join(verbatim))
        manifest["predictions"].append({"arm": arm, "source": path, **identity(content),
                                        "records": len(projected), "verbatim_records": len(verbatim)})
    comparison = io.StringIO(newline="")
    table = csv.writer(comparison, lineterminator="\n")
    table.writerow(("item_id", "case_id", "year", "question_no", "accepted_options",
                    "gpt6_bazi_thick_run1", "gpt6_bazi_thick_run2", "gpt6_bazi_thick_run3"))
    for key in sorted(keys, key=lambda value: value["item_id"]):
        if key["champion100"]:
            table.writerow((key["item_id"], key["case_id"], key["year"], key["question_no"],
                            "|".join(key.get("accepted_answers", [key["answer"]])),
                            *(primary_responses[key["item_id"], run] for run in (1, 2, 3))))
    put("champion100_gpt6_bazi_thick.csv", comparison.getvalue().encode())
    (out / "manifest.json").write_bytes((json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode())

def score(out, arm, subset):
    keys = rows((out / "reference_options.jsonl").read_bytes())
    select = {k["item_id"]: k for k in keys if subset == "all555" or k["champion100"]}
    counts, seen = defaultdict(lambda: [0, 0]), set()
    for record in rows((out / "predictions" / f"{arm}.jsonl").read_bytes()):
        item, run = record["item_id"], record["run"]
        if item not in select:
            continue
        if (item, run) in seen:
            raise ValueError("Duplicate answer")
        seen.add((item, run))
        reference = select[item]
        counts[run][0] += record["answer"] in reference.get("accepted_answers", [reference["answer"]])
        counts[run][1] += 1
    if set(counts) != {1, 2, 3} or any(total != len(select) for _, total in counts.values()):
        raise ValueError("Incomplete set of runs")
    for run, (correct, total) in sorted(counts.items()):
        print(f"{arm} {subset} run {run}: {correct}/{total}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    writer = actions.add_parser("export", help="Read pinned objects from a local BaziQA Git clone")
    writer.add_argument("--repository", type=Path, required=True)
    writer.add_argument("--output", type=Path, default=DATA)
    reader = actions.add_parser("score", help="Score released predictions without Git or network")
    reader.add_argument("--data", type=Path, default=DATA)
    reader.add_argument("--condition", choices=ARMS, default="gpt6_bazi_thick")
    reader.add_argument("--subset", choices=("champion100", "all555"), default="champion100")
    args = parser.parse_args()
    if args.action == "export":
        export(args.repository, args.output)
    else:
        score(args.data, args.condition, args.subset)

if __name__ == "__main__":
    main()
