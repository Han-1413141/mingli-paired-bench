"""Phugpa elemental year and Vimshottari periods for paired, privately reconstructed forms."""
from argparse import ArgumentParser
from datetime import date, datetime, timedelta
from fractions import Fraction
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import natal_migration as natal
from .views import canonical_hash, write_json

PROJECT = Path(__file__).resolve().parents[2]
PROTOCOL = PROJECT / "data/protocols/tibetan-vimshottari.json"
ANIMALS = "鼠 牛 虎 兔 龙 蛇 马 羊 猴 鸟 狗 猪".split()
ELEMENTS = "木 火 土 铁 水".split()
COLOURS = "白 黑 蓝 绿 黄 白 红 白 栗红".split()
LORDS = "计都 金星 太阳 月亮 火星 罗睺 木星 土星 水星".split()
YEARS = (7, 20, 6, 10, 7, 18, 16, 19, 17)


def file_sha(path):
    return sha256(path.read_bytes()).hexdigest()


def phugpa_losar(year):
    from caltib import new_year_day
    return new_year_day(year, engine="phugpa")


def elemental_year(day):
    year = day.year - int(day < phugpa_losar(day.year))
    cycle = (year - 1984) % 60
    mewa = (1950 - year + 4) % 9 + 1
    return {"盘式":"藏式元素占算 · 普巴历生年", "年元素":ELEMENTS[cycle//2 % 5],
            "年属":ANIMALS[cycle % 12], "年阴阳":"阳" if cycle % 2 == 0 else "阴",
            "出生年九宫数":mewa, "九宫色":COLOURS[mewa-1]}


def periods(moon_degree):
    # Rational arithmetic preserves the half-open boundaries of the 27 equal lunar mansions.
    moon = Fraction(str(moon_degree)) % 360
    position = moon * 27 / 360
    first = int(position) % 9
    total = YEARS[first]
    elapsed = (position - int(position)) * total
    balance = total - elapsed
    end = Fraction(0)
    for index in range(9):
        sub = (first + index) % 9
        end += Fraction(total * YEARS[sub], 120)
        if end > elapsed:
            natal_sub = LORDS[sub]
            sub_remaining = end - elapsed
            break
    # Use age since birth and the same time horizon for every case.
    timeline = []
    start = -elapsed
    ruler = first
    while start < 120:
        stop = start + YEARS[ruler]
        timeline.append({"大运主":LORDS[ruler], "起年龄":round(float(max(0,start)),4),
                         "止年龄":round(float(min(120,stop)),4)})
        start = stop
        ruler = (ruler + 1) % 9
    return {"方法":"Vimśottarī 月黄经法", "运年天数":365.25, "出生大运主":LORDS[first],
            "出生大运余年":round(float(balance),6), "出生分运主":natal_sub,
            "出生分运余年":round(float(sub_remaining),6), "大运年龄区间":timeline}


def validate(protocol):
    if version("caltib") != protocol["caltib"]["version"]:
        raise ValueError("Historical calendar library version changed")
    for iso in protocol["losar_checks"]:
        day = date.fromisoformat(iso)
        if phugpa_losar(day.year) != day:
            raise ValueError(f"Published Losar date differs: {iso}")
    for ex in protocol["elemental_year_checks"]:
        chart = elemental_year(date.fromisoformat(ex["date"]))
        if (chart["年属"],chart["年元素"],chart["出生年九宫数"]) != (ex["animal"],ex["element"],ex["mewa"]):
            raise ValueError("Published elemental year differs")
    for ex in protocol["vimshottari_checks"]:
        chart = periods(ex["moon_degrees"])
        if chart["出生大运主"] != ex["first"] or abs(chart["出生大运余年"]-ex["balance_years"]) > ex["tolerance"]:
            raise ValueError("Published lord or remaining term differs")
        if "subperiod" in ex and (chart["出生分运主"] != ex["subperiod"] or
                abs(chart["出生分运余年"]*365.25-ex["subperiod_remaining_days"]) > ex["tolerance_days"]):
            raise ValueError("Published birth subperiod differs")


def moon_at(utc):
    moment, _, ayanamsa, _ = natal.geometry(utc,natal.HK_LAT,natal.HK_LON)
    return (natal.positions(moment)["月亮"] - ayanamsa) % 360


def sensitivity(utc, seconds):
    alternatives = [periods(moon_at(utc+timedelta(seconds=offset))) for offset in (-seconds,0,seconds)]
    return {"time_window_each_side_seconds":seconds,
            "birth_mahadasha_lords":sorted({r["出生大运主"] for r in alternatives}),
            "birth_antardasha_lords":sorted({r["出生分运主"] for r in alternatives}),
            "first_major_boundary_age_range":[min(r["出生大运余年"] for r in alternatives),
                                             max(r["出生大运余年"] for r in alternatives)]}


def material(root, protocol):
    audit = json.loads((root/"private/source-audit.json").read_bytes())
    handoff = json.loads((root/"handoff.json").read_bytes())
    if handoff["case_ids"] != protocol["case_order"]:
        raise ValueError("Registered cases or their order changed")
    rows = []
    inputs = []
    for case in protocol["case_order"]:
        path = lambda track: root/"forms"/track/"packets"/(case+".json")
        blind = json.loads(path("no_chart").read_bytes())
        india = json.loads(path("jyotish").read_bytes())
        base_chart = india.pop("chart")
        if blind.pop("chart") is not None or blind != india or len(blind["questions"]) != 5:
            raise ValueError("Original arm has different common fields")
        audit_row = audit[case]
        birth = {k:audit_row["birth"][k] for k in
                 ("year","month","day","hour","minute","place","timezone","approximate","utc_offset","dst")}
        rows.append([case,file_sha(path("no_chart")),file_sha(path("jyotish")),audit_row["utc"],birth,
                     audit_row["source"],audit_row["source_blob"]])
        inputs.append((case,blind,base_chart,datetime.fromisoformat(audit_row["utc"]),birth))
    if canonical_hash(rows) != protocol["material_sha256"]:
        raise ValueError("Questions, D1 chart, birth material or provenance changed")
    return inputs


def build(root, output, protocol):
    if output.exists() or output.is_relative_to(PROJECT):
        raise ValueError("Choose a fresh output directory outside the public repository")
    hashes = {t:{} for t in protocol["tracks"]}
    inputs = material(root,protocol)
    audits = {}
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"export"
        for track in hashes:
            (stage/"forms"/track/"packets").mkdir(parents=True)
        for case,shared,base_chart,utc,birth in inputs:
            day = date(birth["year"],birth["month"],birth["day"])
            tibetan = elemental_year(day)
            if any(elemental_year(day+timedelta(days=k)) != tibetan for k in (-1,1)):
                raise ValueError("Published civil date is too near Losar for transfer without a dawn convention")
            moon = base_chart["星体"]["月亮"]["黄经度"]
            if abs((moon_at(utc)-moon+180) % 360-180) > 0.000006:
                raise ValueError("The astronomical calculation does not reproduce the frozen D1 Moon")
            # The primary minute-resolution check and separately labeled coarse-time sensitivity use the same D1 convention.
            nominal = sensitivity(utc,30)
            if any(len(nominal[k]) != 1 for k in ("birth_mahadasha_lords","birth_antardasha_lords")):
                raise ValueError("Primary clock window changes the natal period lord")
            coarse = 1800 if birth["minute"] == 0 else 900 if birth["minute"] == 30 else 30
            losars = [phugpa_losar(day.year+i) for i in (-1,0,1)]
            audits[case] = {"losar_day_margin":min(abs((day-y).days) for y in losars),
                            "primary":nominal, "round_clock_sensitivity":sensitivity(utc,coarse) if coarse!=30 else nominal}
            charts = {"tibetan_phugpa_mewa":tibetan, "jyotish_vimshottari":{**base_chart, "运限":periods(moon)}}
            for track,chart in charts.items():
                out = stage/"forms"/track/"packets"/(case+".json")
                write_json(out,{**shared,"chart":chart})
                hashes[track][case] = file_sha(out)
        write_json(stage/"boundary-audit.json",audits)
        write_json(stage/"handoff.json",{"case_count":len(inputs),"questions_per_track":30,
                                         "effective_material_sha256":protocol["material_sha256"],
                                         "packet_sha256":hashes})
        if file_sha(stage/"handoff.json") != protocol["handoff_sha256"]:
            raise ValueError("Derived packet checksums differ from the registered comparison")
        stage.rename(output)


def main():
    cli = ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command",required=True)
    commands.add_parser("validate")
    prepare = commands.add_parser("prepare-hkg")
    prepare.add_argument("--root",required=True,type=Path)
    prepare.add_argument("--out",required=True,type=Path)
    args = cli.parse_args()
    protocol = json.loads(PROTOCOL.read_bytes())
    validate(protocol)
    if args.command == "prepare-hkg":
        build(args.root.resolve(),args.out.resolve(),protocol)
    print("Validated 10 Losar dates, 3 elemental years and 3 published period calculations.")


if __name__ == "__main__":
    main()
