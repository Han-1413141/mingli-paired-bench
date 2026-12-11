"""Offline walkthrough. The preset responses are fabricated and use only the bundled examples."""
import argparse
from pathlib import Path

from mingli_paired.scoring import main as score
from mingli_paired.views import prepare, split_cases, write_json

ROOT = Path(__file__).resolve().parent / "synthetic"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New directory for the walkthrough")
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=False)
    for track, choices in [("bazi", ["B", "E", "D", "A", None, "C"]),
                           ("ziwei", ["A", "A", "D", "B", "B", "C"])]:
        form = prepare(ROOT, out / track, track, "demo")
        rows = [dict(item_id=f"T0{i}", status="answered" if letter else "abstain", choice=letter)
                for i, letter in enumerate(choices, 1)]
        answers = out / (track + "-answers.json")
        write_json(answers, dict(form_id=form["form_id"], rows=rows))
        score(["score", "--form", str(out / track / "form.json"), "--answers", str(answers),
               "--keys", str(ROOT / "keys.jsonl"), "--out", str(out / (track + "-report.json"))])
    score(["compare", "--left-form", str(out / "bazi/form.json"),
           "--left-answers", str(out / "bazi-answers.json"),
           "--right-form", str(out / "ziwei/form.json"),
           "--right-answers", str(out / "ziwei-answers.json"), "--keys", str(ROOT / "keys.jsonl"),
           "--out", str(out / "paired-report.json")])
    write_json(out / "split.json", split_cases(ROOT, "demo"))
    print(f"Synthetic walkthrough complete: {out.resolve()}")


if __name__ == "__main__":
    main()
