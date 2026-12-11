"""Build three birth-date views of the frozen Hong Kong and civil-register questions."""
import argparse
import calendar
from collections import Counter
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "data/protocols/paulus-seven-lots.json"
TRACKS = ("modern_life_path", "modern_cardology", "modern_ladini")
MASTER = {11, 22, 33}
RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUITS = ("红桃", "梅花", "方块", "黑桃")
CAMP_366 = "d560090fa344572b9906a2d7976f27d3654b68f5840e3272033abf9373461e51"


def read_json(path):
    return json.loads(path.read_bytes())


def read_lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines() if line]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def write_lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    path.write_bytes(text.encode("utf-8"))


def digits(value):
    return sum(map(int, str(value)))


def life_reduce(value):
    while value > 9 and value not in MASTER:
        value = digits(value)
    return value


def life_path(birth):
    return life_reduce(sum(life_reduce(n) for n in (birth.month, birth.day, birth.year)))


def card_code(birth):
    ordinal = 55 - 2 * birth.month - birth.day
    if ordinal == 0:
        return "JOKER"
    suit, rank = divmod(ordinal - 1, 13)
    return RANKS[rank] + "HCDS"[suit]


def ladini_reduce(value):
    while value > 22:
        value = digits(value)
    return value


def ladini_points(birth):
    day = ladini_reduce(birth.day)
    month = birth.month
    year = ladini_reduce(digits(birth.year))
    subtotal = day + month + year
    bottom = ladini_reduce(subtotal)
    return (day, month, year, bottom, ladini_reduce(subtotal + bottom))


def charts(birth):
    code = card_code(birth)
    card = "Joker（王牌）" if code == "JOKER" else SUITS["HCDS".index(code[-1])] + code[:-1]
    return {
        TRACKS[0]: {"方法": "Decoz 分项约减法，保留主数11、22、33", "生命路径数": life_path(birth)},
        TRACKS[1]: {"方法": "Cardology 普通扑克牌生日表", "出生牌": card},
        TRACKS[2]: {"方法": "Ladini 命运矩阵，超过22逐位相加", **dict(zip(
            ("A 日点", "B 月点", "C 年点", "D 底点", "E 中心"), ladini_points(birth)))},
    }


def reference_checks():
    life_examples = {"1936-10-12": 5, "1911-11-22": 9, "1990-08-12": 3, "1983-11-22": 9}
    for text, expected in life_examples.items():
        demand(life_path(date.fromisoformat(text)) == expected, "Decoz worked example differs")
    # Synthetic edge checks for the three permitted final master values.
    for text, expected in (("2000-01-08", 11), ("1990-11-01", 4), ("2000-11-09", 22),
                           ("2009-11-11", 33)):
        demand(life_path(date.fromisoformat(text)) == expected, "Life path master-number handling differs")
    table = "".join(f"{month:02}-{day:02} {card_code(date(2000, month, day))}\n"
                    for month in range(1, 13) for day in range(1, calendar.monthrange(2000, month)[1] + 1))
    demand(sha256(table.encode("ascii")).hexdigest() == CAMP_366, "Camp table differs")
    examples = {"1987-11-28": (10, 11, 7, 10, 11), "1992-06-23": (5, 6, 21, 5, 10),
                "1990-05-15": (15, 5, 19, 12, 6)}
    for text, expected in examples.items():
        demand(ladini_points(date.fromisoformat(text)) == expected, "Ladini public worked example differs")
    demand(ladini_reduce(22) == 22, "22 must be retained")
    for sample, before, after in (("2000-02-28", "2000-02-27", "2000-02-29"),
                                  ("1900-03-01", "1900-02-28", "1900-03-02"),
                                  ("2000-12-31", "2000-12-30", "2001-01-01")):
        day = date.fromisoformat(sample)
        demand((day - timedelta(days=1)).isoformat() == before and
               (day + timedelta(days=1)).isoformat() == after, "Gregorian boundary differs")


def hk_input(hong_kong, lock):
    audit = read_json(hong_kong / "private/source-audit.json")
    ids = read_json(hong_kong / "handoff.json")["case_ids"]
    demand(len(ids) == 6 and set(ids) == set(lock["hong_kong_source"]), "Unexpected Hong Kong selection")
    for cid in ids:
        path = hong_kong / "forms/no_chart/packets" / f"{cid}.json"
        saved = lock["hong_kong_source"][cid]
        demand(digest(path) == saved["no_chart_sha256"], "Hong Kong no-chart input changed")
        packet = read_json(path)
        demand(packet["case_id"] == cid and len(packet["questions"]) == 5 and packet["chart"] is None,
               "Hong Kong case or packet structure changed")
        row = audit[cid]
        demand(sha256(row["utc"].encode()).hexdigest() == saved["utc_sha256"], "Hong Kong UTC changed")
        birth = row["birth"]
        civil = datetime(*(birth[key] for key in ("year", "month", "day", "hour", "minute")))
        recorded = datetime.fromisoformat(civil.isoformat() + birth["utc_offset"])
        expected = datetime.fromisoformat(row["utc"])
        demand(expected.tzinfo is not None and recorded == expected and packet["birth_calendar_year"] == civil.year,
               "Hong Kong source local civil date does not match the registered instant")
        yield cid, civil, packet


def archive_input(archive, lock):
    forms = archive / "participant/no_chart/questions.jsonl"
    evidence = archive / "judge/evidence.jsonl"
    demand(digest(forms) == lock["archive_no_chart_sha256"] and digest(evidence) == lock["archive_evidence_sha256"],
           "The frozen archive form or source-clock roster changed")
    rows, clocks = read_lines(forms), read_lines(evidence)
    ids = [row["item_id"] for row in rows]
    demand(len(rows) == len(set(ids)) == 305 and ids == [row["item_id"] for row in clocks],
           "Archive selection has changed")
    people = set()
    for row, record in zip(rows, clocks):
        demand(set(row) == {"item_id", "question", "common_facts", "response_format"} and row["response_format"] == "integer",
               "Unexpected archive participant field")
        clock = record["clock_validation"]
        civil = datetime.fromisoformat(clock["local_clock"])
        utc = datetime.fromisoformat(clock["nominal_utc"])
        demand(clock["clock_supported"] is True and civil - utc == timedelta(seconds=clock["offset_seconds"])
               and civil.year == row["common_facts"]["出生年"] and clock["ogid"] and clock["ogid"] not in people,
               "Archive clock or source identity is inconsistent")
        people.add(clock["ogid"])
        yield row["item_id"], civil, row


def sensitivity(civil, counters):
    day = civil.date()
    baseline = charts(day)
    for label, delta in (("previous_civil_day", timedelta(days=-1)), ("next_civil_day", timedelta(days=1)),
                         ("minus_15min", timedelta(minutes=-15)), ("plus_15min", timedelta(minutes=15))):
        other_day = (civil + delta).date()
        shifted = charts(other_day)
        c = counters.setdefault(label, Counter())
        c["date_changed"] += day != other_day
        for track in TRACKS:
            c[track] += baseline[track] != shifted[track]
    # This reference is a comparison of versions and is never shown to participants.
    classic = sum(map(int, day.strftime("%Y%m%d")))
    while classic > 9:
        classic = digits(classic)
    counters.setdefault("life_path_versions", Counter())["differs_from_1_to_9"] += life_path(day) != classic


def build(hong_kong, archive, output):
    reference_checks()
    lock = read_json(LOCK)
    output = output.resolve()
    demand(not output.is_relative_to(ROOT) and not output.exists(), "Select a fresh directory outside the public repository")
    output.parent.mkdir(parents=True, exist_ok=True)
    manifests, stats = {}, {"hong_kong": {}, "archive": {}}
    with TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "bundle"
        hks = list(hk_input(hong_kong, lock))
        arcs = list(archive_input(archive, lock))
        for group, people in (("hong_kong", hks), ("archive", arcs)):
            for _, clock, _ in people:
                sensitivity(clock, stats[group])
        handoffs = []
        for track in TRACKS:
            packets = {}
            for cid, civil, base in hks:
                path = stage / "hong-kong/forms" / track / "packets" / f"{cid}.json"
                write_json(path, {**base, "chart": charts(civil.date())[track]})
                saved = read_json(path)
                demand({**saved, "chart": None} == base, "Hong Kong question or common field changed")
                packets[cid] = digest(path)
                if cid == "C011":
                    handoffs.append({"track": track, "case_id": cid, "packet_path": path.relative_to(stage).as_posix(),
                                     "packet_sha256": packets[cid], "item_ids": [q["item_id"] for q in base["questions"]]})
            path = stage / "archive/participant" / track / "questions.jsonl"
            write_lines(path, [{**base, "chart": charts(civil.date())[track]} for _, civil, base in arcs])
            serialized = read_lines(path)
            demand([{k:v for k,v in r.items() if k != "chart"} for r in serialized] == [r for _,_,r in arcs],
                   "Archive integer question or shared fact changed")
            manifests[track] = {"hong_kong_packet_sha256": packets, "archive_sha256": digest(path),
                                "archive_items": len(serialized)}
        summary = {"schema":"modern-birth-methods/1", "hong_kong_people":len(hks), "hong_kong_questions":30,
                   "archive_people_and_questions":len(arcs), "source_lock_sha256":digest(LOCK),
                   "track_manifests":manifests, "sensitivity":stats,
                   "reference_checks":{"decoz_published_dates":4, "camp_calendar_days":366,
                                       "camp_normalized_table_sha256":CAMP_366, "ladini_published_dates":3}}
        write_json(stage / "summary.json", summary)
        write_json(stage / "first-case-handoff.json", {"packets":handoffs})
        stage.rename(output)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("hong-kong", "archive", "out"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.hong_kong, args.archive, args.out), indent=2, ensure_ascii=False))
