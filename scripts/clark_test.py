"""Build a private facsimile from the identified PDF and score Clark Test 1 offline."""
import argparse
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/sources/clark-test.json"
GROUPS = (("ABCDE", (1, 2, 3, 4, 5)), ("LMNOP", (21, 22, 23, 24, 25)))
CASES = {case: ids for names, ids in GROUPS for case in names}
# Fractions of each source page, in printed reading order. Exclude the editorial.
CHART_PANELS = {
    20: [(0.12, .483, .525, .937), (.539, .483, .941, .938)],
    21: [(.035, .025, .437, .471), (.447, .025, .850, .474),
         (.037, .48, .435, .929), (.448, .48, .853, .931)],
    22: [(.145, .028, .539, .477), (.55, .028, .951, .477),
         (.145, .491, .537, .932), (.55, .491, .952, .932)],
}
INSTRUCTIONS = (
    "Work through Part I before Part II. Study all five charts and all five "
    "histories in the part. Then consider one history at a time. Rank all five "
    "charts for that history from most to least likely. Use each number exactly "
    "once in that row. The same chart may lead the ranking for other histories. "
    "Return a JSON object with one rankings array containing objects with "
    "case_id and ranking (an array of five integer chart numbers)."
)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


@contextmanager
def private_output(path):
    path = path.resolve()
    if path == ROOT or path.is_relative_to(ROOT) or ROOT.is_relative_to(path):
        raise ValueError("Choose a private output directory outside the repository.")
    if path.exists():
        raise ValueError("Use a new output directory.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent, prefix=".clark-build-") as temp:
        stage = Path(temp) / "bundle"
        stage.mkdir()
        yield stage
        stage.rename(path)


def validate_key(key):
    if not isinstance(key, dict) or set(key) != set(CASES):
        raise ValueError("Key must cover the ten histories.")
    for names, ids in GROUPS:
        values = [key[name] for name in names]
        if any(type(v) is not int for v in values) or set(values) != set(ids):
            raise ValueError("Source key must be one-to-one within each part.")


def build(pdf, output):
    import fitz
    source = read(SOURCE)
    if file_hash(pdf) != source["pdf"]["sha256"]:
        raise ValueError("Source hash differs from the documented facsimile.")
    with private_output(output) as stage:
        participant = stage / "participant"
        organizer = stage / "organizer"
        ids = iter([n for _, numbers in GROUPS for n in numbers])
        with fitz.open(pdf) as doc:
            if len(doc) != source["pdf"]["pages"]:
                raise ValueError("Unexpected PDF length.")
            text = doc[35].get_text().split("Female cases", 1)[1].split("Astrologers who wish", 1)[0]
            pairs = re.findall(r"(?<!\d)(\d{1,2})\s*-\s*([A-EL-P0])\b", text)
            key = {letter.replace("0", "O"): int(number) for number, letter in pairs}
            validate_key(key)
            if len(pairs) != 10:
                raise ValueError("Expected ten distinct pairs in printed key.")
            write(organizer / "key.json", key)
            parts = [{"part": i, "charts": [], "histories": []} for i in (1, 2)]
            for page_no, panels in CHART_PANELS.items():
                page = doc[page_no - 1]
                for panel in panels:
                    number = next(ids)
                    part = parts[int(number > 5)]
                    rel = Path(f"part-{part['part']}/chart-{number:02d}.png")
                    dest = participant / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    width, height = page.rect.width, page.rect.height
                    clip = fitz.Rect(*(x * dim for x, dim in zip(panel, (width, height, width, height))))
                    page.get_pixmap(matrix=fitz.Matrix(2.5, 2.5), clip=clip).save(dest)
                    part["charts"].append(dict(chart=number, file=rel.as_posix(), sha256=file_hash(dest)))
            for index, letter in enumerate("ALBMCNDOEP"):
                part = parts[index % 2]
                rel = Path(f"part-{part['part']}/history-{letter}.png")
                dest = participant / rel
                doc[22 + index].get_pixmap(matrix=fitz.Matrix(2, 2)).save(dest)
                part["histories"].append(dict(case_id=letter, file=rel.as_posix(), sha256=file_hash(dest)))
        write(participant / "manifest.json", {
            "condition": "private_local_facsimile", "pdf_sha256": source["pdf"]["sha256"],
            "instructions": INSTRUCTIONS, "parts": parts,
        })


def score(key, answers):
    validate_key(key)
    rows = answers.get("rankings") if isinstance(answers, dict) else None
    if not isinstance(rows, list) or len(rows) != len(CASES):
        raise ValueError("A full participant must supply ten rankings.")
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each history requires a ranking object.")
        case, ranking = row.get("case_id"), row.get("ranking")
        if not isinstance(case, str) or case not in CASES or case in result:
            raise ValueError("Missing, duplicate or unrecognized history ID.")
        if not isinstance(ranking, list) or len(ranking) != 5 or any(type(v) is not int for v in ranking):
            raise ValueError(f"{case}: expected a list of five integer chart numbers.")
        if set(ranking) != set(CASES[case]):
            raise ValueError(f"{case}: ranking must be a permutation of its own part.")
        result[case] = 1 + ranking.index(key[case])
    frequencies = Counter(result.values())
    return {
        "case_count": len(result), "rank_sum": sum(result.values()),
        "first_choice_hits": frequencies[1], "first_choice_accuracy": frequencies[1] / len(result),
        "rank_frequencies": [frequencies[i] for i in range(1, 6)],
    }


def reference(source):
    result = {}
    for name, group in source["historical_reference"].items():
        rows = group["rows"]
        if len(rows) != 20 or len({row[0] for row in rows}) != 20:
            raise ValueError("Expected twenty unique anonymous participant IDs.")
        totals = [0] * 5
        for identifier, counts, reported_sum in rows:
            if len(counts) != 5 or any(type(v) is not int or v < 0 for v in counts) or sum(counts) != 10:
                raise ValueError(f"Invalid rank counts for {identifier}.")
            if sum(rank * n for rank, n in enumerate(counts, 1)) != reported_sum:
                raise ValueError(f"Row arithmetic differs for {identifier}.")
            totals = [a + b for a, b in zip(totals, counts)]
        overall = sum(rank * n for rank, n in enumerate(totals, 1))
        observed = dict(participants=len(rows), histories_per_participant=10, rankings=sum(totals),
                        rank_frequencies=totals, first_choice_hits=totals[0],
                        first_choice_accuracy=totals[0] / sum(totals),
                        total_rank_sum=overall, mean_participant_rank_sum=overall / len(rows))
        if any(observed[k] != v for k, v in group["expected"].items()):
            raise ValueError(f"Aggregate differs for {name}.")
        result[name] = observed
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest="cmd", required=True)
    make = cmd.add_parser("build")
    make.add_argument("--pdf", type=Path, required=True)
    make.add_argument("--out", type=Path, required=True)
    grading = cmd.add_parser("score")
    grading.add_argument("--key", type=Path, required=True)
    grading.add_argument("--predictions", type=Path, required=True)
    cmd.add_parser("reference")
    args = cli.parse_args()
    if args.cmd == "build":
        build(args.pdf, args.out)
        print("Created a participant folder and a separate organizer key.")
    else:
        value = reference(read(SOURCE)) if args.cmd == "reference" else score(read(args.key), read(args.predictions))
        print(json.dumps(value, indent=2))


if __name__ == "__main__":
    main()
