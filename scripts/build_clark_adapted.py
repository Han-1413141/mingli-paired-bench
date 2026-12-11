"""Draw fresh charts and package independently written summaries from private facts."""
import argparse
from datetime import datetime, timedelta
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import swisseph as swe

from clark_test import CASES, GROUPS, INSTRUCTIONS, SOURCE, file_hash, private_output, read, write


SIGNS = ("Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis")
BODIES = (
    ("Sun", swe.SUN), ("Moon", swe.MOON), ("Mercury", swe.MERCURY),
    ("Venus", swe.VENUS), ("Mars", swe.MARS), ("Jupiter", swe.JUPITER),
    ("Saturn", swe.SATURN), ("Uranus", swe.URANUS), ("Neptune", swe.NEPTUNE),
    ("Pluto", swe.PLUTO), ("Mean N. node", swe.MEAN_NODE),
)
ZONE_HOURS_WEST = {"EST": 5, "CST": 6}
DARK = "#23364b"
BLUE = "#235773"


def position(lon):
    arcmin = round((lon % 360) * 60) % 21600
    return f"{(arcmin % 1800) // 60:02d}° {SIGNS[arcmin // 1800]} {arcmin % 60:02d}′"


def draw(record, dest):
    utc = datetime.fromisoformat(record["local"]) + timedelta(hours=ZONE_HOURS_WEST[record["printed_zone"]])
    jd = swe.julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60)
    cusps, axes = swe.houses(jd, record["latitude"], record["longitude"], b"P")
    # Some bindings expose the unused zero slot from the Swiss Ephemeris C API.
    cusps = cusps[-12:]
    asc = axes[0]
    diff = (asc - record["printed_asc_deg"] + 180) % 360 - 180
    if abs(diff) > 0.75:
        raise ValueError(f"Chart {record['chart']}: check the time, zone and printed ascendant.")
    flags = swe.FLG_MOSEPH | swe.FLG_SPEED
    bodies = []
    for name, body in BODIES:
        ecl = swe.calc_ut(jd, body, flags)[0]
        eq = swe.calc_ut(jd, body, flags | swe.FLG_EQUATORIAL)[0]
        bodies.append((name, ecl[0], ecl[3], eq[1]))

    def point(lon, r):
        theta = math.radians(lon - asc + 180)
        return (r * math.cos(theta), r * math.sin(theta))

    fig = plt.figure(figsize=(11.6, 7.3), facecolor="white")
    fig.text(.055, .93, f"Chart {record['chart']}", color=DARK, size=24, weight="bold")
    fig.text(.055, .885, "Tropical zodiac  /  Placidus houses", color=BLUE, size=12)
    ax = fig.add_axes((.025, .08, .58, .77), aspect="equal", xlim=(-1.14, 1.14), ylim=(-1.14, 1.14))
    ax.axis("off")
    for radius in (1, .83, .69):
        ax.add_patch(Circle((0, 0), radius, color=BLUE, fill=False, linewidth=1))
    for i, sign in enumerate(SIGNS):
        lon = i * 30
        ax.plot(*zip(point(lon, .83), point(lon, 1)), color=BLUE, linewidth=1)
        ax.text(*point(lon + 15, .91), sign, ha="center", va="center", size=10, color=DARK)
    for i, cusp in enumerate(cusps):
        ax.plot(*zip(point(cusp, .17), point(cusp, .69)), color="#8796a4", linewidth=1.5 if i % 3 == 0 else .6)
        midpoint = cusp + (cusps[(i + 1) % 12] - cusp) % 360 / 2
        ax.text(*point(midpoint, .43), str(i + 1), ha="center", va="center", color=BLUE, size=9)
    for _, lon, _, _ in bodies:
        ax.plot(*zip(point(lon, .7), point(lon, .82)), color="#9b4520", linewidth=1.9)
    for lon, label in ((asc, "ASC"), (axes[1], "MC")):
        ax.text(*point(lon, 1.09), label, ha="center", va="center", size=10, weight="bold", color=DARK)

    fig.text(.62, .89, "Body", weight="bold", color=DARK)
    fig.text(.77, .89, "Longitude", weight="bold", color=DARK)
    fig.text(.904, .89, "Decl.", weight="bold", color=DARK)
    for i, (name, lon, speed, dec) in enumerate(bodies):
        y = .845 - i * .039
        fig.text(.62, y, name, size=10.3, color=DARK)
        fig.text(.77, y, position(lon) + (" R" if speed < 0 else ""), size=10.3, color=DARK)
        fig.text(.904, y, f"{dec:+.2f}°", size=10.3, color=DARK)
    fig.text(.62, .381, "House cusps", weight="bold", color=DARK)
    for i, cusp in enumerate(cusps):
        x, y = .62 + (i // 6) * .18, .338 - (i % 6) * .042
        fig.text(x, y, f"{i+1:2}    {position(cusp)}", size=10.2, color=DARK)
    fig.text(.055, .044, "Orange marks show body longitudes.   R = retrograde.   Declination is positive north.", color=BLUE, size=10)
    fig.savefig(dest, dpi=120, metadata={"Software": "Clark adapted chart renderer"})
    plt.close(fig)
    return {"chart": record["chart"], "asc_abs_error_arcmin": round(abs(diff) * 60, 2)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--chart-facts", type=Path, required=True)
    cli.add_argument("--summaries", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    charts, histories = read(args.chart_facts), read(args.summaries)
    if [x["chart"] for x in charts] != [num for _, nums in GROUPS for num in nums]:
        raise ValueError("Expected the ten charts in the original part order.")
    if set(histories) != set(CASES) or any(not isinstance(v, str) or not v.strip() for v in histories.values()):
        raise ValueError("Expected ten separately written summaries.")
    with private_output(args.out) as dest:
        participant = dest / "participant"
        participant.mkdir()
        checks = []
        parts = []
        for part_no, (names, ids) in enumerate(GROUPS, 1):
            part = {"part":part_no, "group":"male" if part_no == 1 else "female", "charts": [], "histories": []}
            for chart in (r for r in charts if r["chart"] in ids):
                image_path = participant / f"chart-{chart['chart']:02d}.png"
                checks.append(draw(chart, image_path))
                part["charts"].append({"chart":chart["chart"], "file":image_path.name, "sha256":file_hash(image_path)})
            for name in names:
                part["histories"].append({"case_id":name, "text":histories[name]})
            parts.append(part)
        write(participant / "manifest.json", {
            "condition":"redrawn_short_biographies_v1", "source_pdf_sha256":read(SOURCE)["pdf"]["sha256"],
            "instructions":INSTRUCTIONS, "presentation":"Use Part I before Part II, in two fresh contexts; no feedback between parts.",
            "parts":parts
        })
        write(dest / "organizer/build.json", {
            "source_inputs":{"chart_facts_sha256":file_hash(args.chart_facts), "summaries_sha256":file_hash(args.summaries)},
            "engine":f"Swiss Ephemeris {swe.version}, Moshier, tropical geocentric; Placidus",
            "ascendant_checks":checks, "manifest_sha256":file_hash(participant/"manifest.json")
        })
    print(f"Built {len(checks)} new drawings. Largest ascendant discrepancy {max(x['asc_abs_error_arcmin'] for x in checks)} arcmin.")


if __name__ == "__main__":
    main()
