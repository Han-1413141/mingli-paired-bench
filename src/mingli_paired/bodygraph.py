"""Compute gate and line activations for a UTC instant, following the Rave Mandala."""
from __future__ import annotations

import math
from datetime import datetime, timezone

import astronomy

WHEEL = (41,19,13,49,30,55,37,63,22,36,25,17,21,51,42,3,27,24,2,23,8,20,
         16,35,45,12,15,52,39,53,62,56,31,33,7,4,29,59,40,64,47,6,46,18,
         48,57,32,50,28,44,1,43,14,34,9,5,26,11,10,58,38,54,61,60)
CENTER_GATES = {
    "头顶": (64,61,63), "阿基那": (47,24,4,17,43,11),
    "喉": (62,23,56,16,20,31,8,33,45,12,35), "G": (1,7,13,10,25,15,46,2),
    "意志": (51,21,26,40), "脾": (48,57,44,50,32,28,18),
    "情绪": (36,22,37,6,49,55,30), "荐骨": (34,5,14,29,27,59,42,3,9),
    "根": (53,60,52,54,38,58,19,39,41),
}
CENTER = {gate:name for name, gates in CENTER_GATES.items() for gate in gates}
CHANNELS = ((1,8),(2,14),(3,60),(4,63),(5,15),(6,59),(7,31),(9,52),(10,20),
            (10,34),(10,57),(11,56),(12,22),(13,33),(16,48),(17,62),(18,58),
            (19,49),(20,34),(20,57),(21,45),(23,43),(24,61),(25,51),(26,44),
            (27,50),(28,38),(29,46),(30,41),(32,54),(34,57),(35,36),(37,40),
            (39,55),(42,53),(47,64))
BODIES = {"月亮":"Moon","水星":"Mercury","金星":"Venus","火星":"Mars","木星":"Jupiter",
          "土星":"Saturn","天王星":"Uranus","海王星":"Neptune","冥王星":"Pluto"}


def position(longitude):
    index = int(((longitude - 302.0) % 360.0) / (360.0 / 384))
    return f"{WHEEL[index // 6]}.{index % 6 + 1}"


def positions(moment):
    solar = astronomy.SunPosition(moment).elon
    state = astronomy.RotateState(astronomy.Rotation_EQJ_ECT(moment),
                                  astronomy.GeoMoonState(moment))
    # n = k × (r × v), the ascending node of the instantaneous lunar orbit.
    node = math.degrees(math.atan2(state.y*state.vz-state.z*state.vy,
                                   state.x*state.vz-state.z*state.vx)) % 360
    longs = {"太阳":solar, "地球":(solar+180)%360, "北交点":node, "南交点":(node+180)%360}
    for label, body_name in BODIES.items():
        vector = astronomy.GeoVector(getattr(astronomy.Body,body_name), moment, True)
        longs[label] = astronomy.Ecliptic(vector).elon
    return longs


def topology(gates):
    active = [(a,b) for a,b in CHANNELS if a in gates and b in gates]
    neighbors = {}
    for a,b in active:
        left,right = CENTER[a],CENTER[b]
        neighbors.setdefault(left,set()).add(right)
        neighbors.setdefault(right,set()).add(left)
    throat = set()
    queue = ["喉"] if "喉" in neighbors else []
    while queue:
        center = queue.pop()
        if center not in throat:
            throat.add(center)
            queue.extend(neighbors[center]-throat)
    motor = bool(throat.intersection(("根","意志","情绪","荐骨")))
    if "荐骨" in neighbors:
        hd_type = "显示生产者" if motor else "生产者"
    elif motor:
        hd_type = "显示者"
    else:
        hd_type = "投射者" if neighbors else "反映者"
    return {"通道":[f"{a}-{b}" for a,b in active], "已定义中心":sorted(neighbors),
            "类型":hd_type}


def chart(utc):
    if utc.tzinfo is None:
        raise ValueError("UTC input needs an explicit offset")
    d = utc.astimezone(timezone.utc)
    moment = astronomy.Time.Make(d.year,d.month,d.day,d.hour,d.minute,d.second+d.microsecond/1e6)
    target = (astronomy.SunPosition(moment).elon-88)%360
    design = astronomy.SearchSunLongitude(target,moment.AddDays(-96),16)
    if design is None:
        raise ValueError("No 88-degree solar-arc solution in the bracket")
    side_data = {}
    raw = {}
    for label,t in (("人格",moment),("设计",design)):
        raw[label] = positions(t)
        side_data[label] = {body:position(lon) for body,lon in raw[label].items()}
    gates = {int(value.split(".")[0]) for side in side_data.values() for value in side.values()}
    result = {"人格":side_data["人格"],"设计":side_data["设计"],**topology(gates),
              "人生角色":side_data["人格"]["太阳"].split(".")[1]+"/"+side_data["设计"]["太阳"].split(".")[1]}
    return result, {"出生UTC":moment.Utc().isoformat(), "设计UTC":design.Utc().isoformat(),
                    "两时点相隔日":moment.ut-design.ut, "太阳黄经差_度":(raw["人格"]["太阳"]-raw["设计"]["太阳"])%360,
                    "黄经":raw}
