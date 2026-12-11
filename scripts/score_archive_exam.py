"""Score one private archive track; all invited questions remain in the hit-rate denominator."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean, median


def indexed(path):
    result = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        item = row["item_id"]
        if item in result:
            raise ValueError(f"Duplicate item ID {item}")
        result[item] = row
    return result


def summarize(keys, replies, by_grade):
    extra = replies.keys() - keys.keys()
    if extra:
        raise ValueError(f"Unexpected submission IDs: {sorted(extra)[:3]}")
    counts = defaultdict(Counter)
    errors = defaultdict(list)
    for item, key in keys.items():
        kind = (
            key["stratum"] + "/OGD-" + str(key["ogd_birth_grade"])
            if by_grade
            else key["stratum"]
        )
        count = counts[kind]
        count["offered"] += 1
        if item not in replies or "answer" not in replies[item]:
            count["missing"] += 1
            continue
        value = replies[item]["answer"]
        if value is None:
            count["abstained"] += 1
            continue
        if type(value) is not int or value < 0 or value > 130:
            count["invalid"] += 1
            continue
        err = abs(value - key["answer"])
        errors[kind].append(err)
        count["valid"] += 1
        for tolerance in (0, 1, 5):
            count[f"within_{tolerance}"] += int(err <= tolerance)
    result = {}
    for kind, c in counts.items():
        n = c["offered"]
        result[kind] = dict(
            offered=n,
            valid=c["valid"],
            missing=c["missing"],
            abstained=c["abstained"],
            invalid=c["invalid"],
            coverage=c["valid"] / n,
            exact_count=c["within_0"],
            exact_rate=c["within_0"] / n,
            within_one_rate=c["within_1"] / n,
            within_five_rate=c["within_5"] / n,
            mae_valid_years=mean(errors[kind]) if errors[kind] else None,
            median_absolute_error_valid_years=(
                median(errors[kind]) if errors[kind] else None
            ),
        )
    return result


def score(keys, replies):
    return {
        "by_event": summarize(keys, replies, False),
        "by_event_and_birth_grade": summarize(keys, replies, True),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(score(indexed(args.key), indexed(args.answers)), indent=2)
    if args.out:
        args.out.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
