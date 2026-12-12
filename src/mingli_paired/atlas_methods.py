"""Deterministic projections of documented inputs. No event labels or scoring code."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
import math

PARTS = ("year", "month", "day", "hour")
GRAHAS = {
    "太阳": "Sun", "月亮": "Moon", "火星": "Mars", "水星": "Mercury",
    "木星": "Jupiter", "金星": "Venus", "土星": "Saturn",
}
SIGNS = ("白羊", "金牛", "双子", "巨蟹", "狮子", "处女", "天秤", "天蝎", "射手", "摩羯", "水瓶", "双鱼")
CARDS = (
    "", "魔术师", "女祭司", "女皇", "皇帝", "教皇", "恋人", "战车", "力量", "隐士", "命运之轮",
    "正义", "倒吊人", "死神", "节制", "恶魔", "高塔", "星星", "月亮", "太阳", "审判", "世界",
)
# The cutoff records our research snapshot, never the supposed time of a prediction.
SNAPSHOT = "2026-12-12T20:53:18+08:00"
PILLAR_METHODS = ("birth_pillars", "tieban_tianyuan", "dading_birth", "heluo_lishu")
CIVIL_METHODS = ("yizhangjing", "chenggu", "lunar_animal")
SKY_METHODS = ("jaimini_chara_karaka7", "draconic_mean", "sun_sign")
DATE_METHODS = ("tarot_school", "huangji_yunshi")
METHODS = {
    "birth_pillars": ("十神、纳音和旬空", "east-asia:EA01", "representation"),
    "tieban_tianyuan": ("铁板神数·田园派第一条数", "east-asia:EA06", "partial"),
    "dading_birth": ("大定数·先天元数", "cn.dading", "partial"),
    "heluo_lishu": ("河洛理数·先后天卦与大限", "east-asia:EA05", "partial"),
    "yizhangjing": ("达摩一掌经·年、月、日、时四宫", "cn.yizhang", "method"),
    "chenggu": ("称骨·四项与总重", "east-asia:EA04", "method"),
    "lunar_animal": ("生肖·正月初一换年", "east-asia:birth-year-animal", "coarse_control"),
    "huangji_yunshi": ("皇极经世·元会运世纪年", "cn.huangji", "year_control"),
    "tarot_school": ("The Tarot School 生日牌", "global:birthcards", "method"),
    "jaimini_chara_karaka7": ("Jaimini 七征象星", "south-asia:jaimini", "partial"),
    "draconic_mean": ("龙首黄道·平均升交点", "global:draconic", "representation"),
    "sun_sign": ("热带黄道太阳星座", "global:sun-sign-columns", "coarse_control"),
}


class NotApplicable(ValueError):
    """A declared input or scope boundary; bugs and broken hashes never enter this category."""


def check(value, message):
    if not value:
        raise ValueError(message)


def tarot_school(d: date):
    """The Tarot School's MM + DD + century + YY rule, including the 19 exception."""
    if not 1900 <= d.year <= 2099:
        raise NotApplicable("outside_published_centuries")
    pair_sum = d.month + d.day + d.year // 100 + d.year % 100
    # Even 3 digits are divided into exactly two pieces, e.g. 116 -> 11 + 6.
    reduced = pair_sum // 10 + pair_sum % 10
    while reduced > 21:
        reduced = reduced // 10 + reduced % 10
    if reduced == 19:
        numbers = [19, 10, 1]
    elif reduced < 10:
        numbers = [9 + reduced, reduced]
    else:
        numbers = [reduced, reduced // 10 + reduced % 10]
    return {"版本": "The Tarot School，力量为8，正义为11",
            "生日牌": [{"牌号": n, "牌名": CARDS[n]} for n in numbers]}


def valid_longitude(number):
    check(type(number) in (int, float) and math.isfinite(number) and 0 <= number < 360,
          "Invalid longitude")
    return number


def arcseconds(deg):
    value = Decimal(str(valid_longitude(deg))) * 3600
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)) % 1296000


def draconic(western, sidereal):
    """Rotate the angular origin. Subtraction in a common sidereal frame cancels ayanamsa."""
    check(western["黄道"] == "热带黄道" and "Lahiri" in sidereal["黄道"], "Unexpected zodiac")
    check("平均升交点" in sidereal["交点"], "Unknown lunar node convention")
    tropical = western["星体"]
    fixed = sidereal["星体"]
    check(len(tropical) == 10 and set(GRAHAS) <= set(tropical), "Incomplete tropical chart")
    shift = (valid_longitude(tropical["太阳"]["黄经度"]) -
             valid_longitude(fixed["太阳"]["黄经度"])) % 360
    node = (valid_longitude(fixed["罗睺"]["黄经度"]) + shift) % 360
    result = {}
    for name, position in tropical.items():
        angle = (valid_longitude(position["黄经度"]) - node) % 360
        if name in GRAHAS:
            second = (valid_longitude(fixed[name]["黄经度"]) - fixed["罗睺"]["黄经度"]) % 360
            check(abs((second - angle + 180) % 360 - 180) < 0.00004, "Mismatched chart frames")
        angle = round(angle, 5) % 360
        result[name] = {"龙首黄经": angle, "星座": SIGNS[int(angle // 30)]}
    return {"基准": "平均月球升交点归零至白羊座起点", "天体": result}


def jaimini(chart, build):
    check("Lahiri" in chart["黄道"], "Expected Lahiri frame")
    values = {eng: arcseconds(chart["星体"][cn]["黄经度"]) for cn, eng in GRAHAS.items()}
    if len({x % 108000 for x in values.values()}) != 7:
        raise NotApplicable("within_sign_tie_at_one_arcsecond")
    inputs = dict(mode="recorded_degrees", time_role="birth", zodiac="sidereal",
                  ayanamsa="Lahiri", longitudes_arcsec=values)
    result = build("jaimini_chara_karaka7", inputs)["chart"]
    expected = sorted(values, key=lambda key: values[key] % 108000, reverse=True)
    check([row["graha"] for row in result["karakas"]] == expected, "Karaka ordering")
    check(result["ak"] == expected[0] and result["dk"] == expected[-1], "Karaka endpoints")
    return {"版本": "Jaimini 七征象星，不用交点，Lahiri 黄经取整角秒",
            "征象星": result["karakas"], "Karakamsha": result["karakamsha"]}


def clock_for_east_asia(birth):
    """The companion adapter fixes UTC+8, so only recorded standard UTC+8 cases qualify."""
    if birth.get("approximate") is not False or any(type(birth.get(k)) is not int
                                                    for k in ("hour", "minute")):
        raise NotApplicable("no_exact_civil_minute")
    offset = birth.get("utc_offset")
    dst = birth.get("dst")
    if not ((offset == "+08:00" and dst is False) or (offset == "+09:00" and dst is True)):
        raise NotApplicable("outside_verified_utc8_standard_time")
    local = datetime(*(birth[k] for k in ("year", "month", "day", "hour", "minute")))
    standard = local - timedelta(hours=int(dst))
    if not 1901 <= standard.year <= 2099:
        raise NotApplicable("outside_calendar_range")
    return standard.isoformat() + "+08:00"


def observation_case(cid, name, fields):
    rows = [dict(case_id=cid, field=key, role=role, source_id="source-" + cid,
                 available_at=SNAPSHOT, allowed_methods=[name], value=value)
            for key, role, value in fields]
    return dict(case_id=cid, information_cutoff=SNAPSHOT, observations=rows)


def chinese_method(cid, name, source, companion):
    fields = []
    if name in PILLAR_METHODS:
        chart = source["bazi"]["四柱"]
        fields.append(("birth_pillars", "birth_time", [chart[p] for p in PARTS]))
    if name in CIVIL_METHODS:
        clock = clock_for_east_asia(source["birth"])
        if name == "lunar_animal":
            data = companion.calendar(clock)
            index = "子丑寅卯辰巳午未申酉戌亥".index(data["lunar_year_branch"])
            return {"换年": "正月初一零时", "生肖": "鼠牛虎兔龙蛇马羊猴鸡狗猪"[index]}
        fields.append(("birth_civil_time", "birth_time", clock))
    if name in ("heluo_lishu", "yizhangjing"):
        fields.append(("sex", "birth_record", source["gender"]))
    if name == "heluo_lishu" and source.get("birth"):
        try:
            clock = clock_for_east_asia(source["birth"])
        except NotApplicable:
            pass
        else:
            fields.append(("birth_civil_time", "birth_time", clock))
    if name == "huangji_yunshi":
        fields.append(("era_year", "study_period", {"era": "CE", "year": source["year"]}))
    if name == "yizhangjing" and companion.calendar(clock)["lunar_month"] < 0:
        raise NotApplicable("leap_month_not_in_text")
    result = companion.chart(observation_case(cid, name, fields), name)
    if result["status"] == "missing_input":
        raise NotApplicable("additional_record_required")
    check(result["status"] == "ok", "Unexpected chart status")
    raw = result["chart"]
    if name == "tieban_tianyuan":
        keep = ("four_pillar_charts", "year_line_branches", "year_line_numbers",
                "lower_sum", "upper_sum", "first_article")
        return {"版本": "铁板神数田园派，第一条数，未考刻", **{k: raw[k] for k in keep}}
    if name == "heluo_lishu":
        keep = ("heaven_number", "earth_number", "prenatal", "yuantang", "postnatal",
                "postnatal_yuantang", "prenatal_limits", "postnatal_limits")
        return {"版本": "史应选本河洛理数", **{k: raw[k] for k in keep}}
    if name == "chenggu":
        check(sum(raw["weights_qian"].values()) == raw["total_qian"], "Weight mismatch")
        return {"版本": "称骨，四表校录，单位为钱", "四项": raw["weights_qian"], "总重": raw["total_qian"]}
    if name == "yizhangjing":
        return {"版本": raw["edition"], "顺逆": raw["direction"], "四宫": raw["positions"]}
    if name == "dading_birth":
        check(raw["added_sticks"] + sum(p["sticks"] for p in raw["pillars"]) == raw["prenatal_number"],
              "Dading sum mismatch")
    if name == "birth_pillars":
        check([p["ganzhi"] for p in raw["pillars"]] == fields[0][2], "Unexpected pillar substitution")
    return raw


def projection(cid, method, source, companion):
    check(method in METHODS, "Unregistered view")
    if method == "tarot_school":
        return tarot_school(source["date"])
    if method == "jaimini_chara_karaka7":
        return jaimini(source["jyotish"], companion.indic)
    if method == "draconic_mean":
        return draconic(source["western"], source["jyotish"])
    if method == "sun_sign":
        sun = source["western"]["星体"]["太阳"]
        check(SIGNS[int(valid_longitude(sun["黄经度"]) // 30)] == sun["星座"], "Sun sign mismatch")
        return {"太阳星座": sun["星座"], "黄道": "热带黄道"}
    return chinese_method(cid, method, source, companion)
