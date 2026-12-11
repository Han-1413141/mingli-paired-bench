"""Independent numeric reference. Requires a separately installed pyswisseph 2.10.3.2."""
from datetime import timezone
import swisseph as swe

BODIES = {
    "太阳": swe.SUN, "月亮": swe.MOON, "北交点": swe.TRUE_NODE,
    "水星": swe.MERCURY, "金星": swe.VENUS, "火星": swe.MARS, "木星": swe.JUPITER,
    "土星": swe.SATURN, "天王星": swe.URANUS, "海王星": swe.NEPTUNE, "冥王星": swe.PLUTO,
}


def reference(utc):
    d = utc.astimezone(timezone.utc)
    hour = d.hour + d.minute / 60 + (d.second + d.microsecond / 1e6) / 3600
    jd = swe.julday(d.year, d.month, d.day, hour)
    flags = swe.FLG_MOSEPH
    sun = swe.calc_ut(jd, swe.SUN, flags)[0][0]
    design = swe.solcross_ut((sun - 88) % 360, jd - 96, flags)
    result = {}
    for side, moment in (("人格", jd), ("设计", design)):
        values = {k:swe.calc_ut(moment, body, flags)[0][0] for k,body in BODIES.items()}
        values["地球"] = (values["太阳"] + 180) % 360
        values["南交点"] = (values["北交点"] + 180) % 360
        result[side] = values
    return result, (design - jd) * 86400
