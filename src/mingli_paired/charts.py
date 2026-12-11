"""Single-method chart views. No inference service or answer keys are required."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path

SCHEMA = "mingli-paired-chart/1"
TRACKS = ("bazi", "ziwei")
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
SEXAGENARY = {STEMS[i % 10] + BRANCHES[i % 12] for i in range(60)}
PALACES = set("命宫 兄弟 夫妻 子女 财帛 疾厄 迁移 仆役 官禄 田宅 福德 父母".split())
MAJOR = set("紫微 天机 太阳 武曲 天同 廉贞 天府 太阴 贪狼 巨门 天相 天梁 七杀 破军".split())
MINOR = set("左辅 右弼 文昌 文曲 天魁 天钺 禄存 天马 擎羊 陀罗 火星 铃星 地空 地劫".split())
POSITIONS = ("year", "month", "day", "hour")
TOOL_ALLOWLIST = {"bazi": ("read_bazi_chart",), "ziwei": ("read_ziwei_chart",)}


class ChartError(ValueError):
    """The requested chart does not meet the track or data requirements."""


def require(test, message):
    if not test:
        raise ChartError(message)


def case_id_ok(case_id):
    return isinstance(case_id, str) and re.fullmatch(r"(?:C[0-9]{3}|SYN[0-9]{3})", case_id) is not None


def keys(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names), "盘面字段不符合约定")


def bounded_int(value, low, high):
    return type(value) is int and low <= value <= high


def member(value, choices):
    return isinstance(value, str) and value in set(choices)


def stated_time(birth):
    """Use recorded local civil time. Only explicit DST for a precise clock time is subtracted."""
    keys_required = ("year", "month", "day", "hour", "minute")
    require(all(type(birth.get(k)) is int for k in keys_required), "缺少出生日期或时分")
    require(type(birth.get("approximate")) is bool, "未说明钟点或时辰精度")
    require(birth.get("dst") is None or type(birth["dst"]) is bool, "无效夏令时标记")
    require(birth.get("gender") in ("male", "female"), "缺少排盘所需性别")
    try:
        wall = datetime(*(birth[k] for k in keys_required))
    except ValueError as error:
        raise ChartError("无效的出生日期或时分") from error
    return wall - timedelta(hours=int(birth.get("dst") is True and not birth["approximate"]))


def validate_view(view, expected_case_id, expected_track):
    """Return only the validated chart. No arbitrary text fields can pass through."""
    require(case_id_ok(expected_case_id) and expected_track in TRACKS, "命例编号或轨道无效")
    keys(view, ("schema", "case_id", "track", "chart"))
    require((view["schema"], view["case_id"], view["track"]) == (SCHEMA, expected_case_id, expected_track),
            "命例编号、术数或版本不一致")
    chart = view["chart"]
    if expected_track == "bazi":
        keys(chart, ("四柱", "大运"))
        keys(chart["四柱"], POSITIONS)
        require(all(member(s, SEXAGENARY) for s in chart["四柱"].values()), "无效干支")
        luck = chart["大运"]
        require(isinstance(luck, list) and len(luck) == 8, "需要八步大运")
        for i, entry in enumerate(luck):
            keys(entry, ("干支", "起岁", "起年"))
            require(member(entry["干支"], SEXAGENARY) and bounded_int(entry["起岁"], 0, 110)
                    and bounded_int(entry["起年"], 1500, 2500), "无效大运")
            if i:
                require(entry["起岁"] == luck[i-1]["起岁"] + 10 and entry["起年"] == luck[i-1]["起年"] + 10,
                        "大运排列不连续")
    else:
        keys(chart, ("五行局", "十二宫"))
        require(member(chart["五行局"], ("水二局", "木三局", "金四局", "土五局", "火六局")), "五行局无效")
        palaces = chart["十二宫"]
        require(isinstance(palaces, list) and len(palaces) == 12, "需要完整十二宫")
        used_names, used_branches, seen_major, seen_minor = set(), set(), set(), set()
        for palace in palaces:
            keys(palace, ("宫名", "宫干支", "身宫", "主星", "辅星", "大限"))
            require(member(palace["宫名"], PALACES) and member(palace["宫干支"], SEXAGENARY)
                    and type(palace["身宫"]) is bool, "宫名、干支或身宫无效")
            used_names.add(palace["宫名"])
            used_branches.add(palace["宫干支"][1])
            ages = palace["大限"]
            require(isinstance(ages, list) and len(ages) == 2 and all(bounded_int(a, 0, 150) for a in ages)
                    and ages[1] - ages[0] == 9, "大限年龄范围无效")
            for field, names, seen in (("主星", MAJOR, seen_major), ("辅星", MINOR, seen_minor)):
                stars = palace[field]
                require(isinstance(stars, list), "星曜应为列表")
                for star in stars:
                    keys(star, ("星名", "亮度", "四化"))
                    require(member(star["星名"], names) and star["星名"] not in seen
                            and member(star["亮度"], ("", *"庙旺得利平不陷"))
                            and member(star["四化"], ("", *"禄权科忌")), "星曜重复或属性无效")
                    seen.add(star["星名"])
        require(used_names == PALACES and used_branches == set(BRANCHES) and seen_major == MAJOR
                and seen_minor == MINOR and sum(p["身宫"] for p in palaces) == 1, "十二宫、身宫或星曜不全")
    return deepcopy(chart)


def make_view(case_id, track, chart):
    view = dict(schema=SCHEMA, case_id=case_id, track=track, chart=chart)
    validate_view(view, case_id, track)
    return view


def ordered_palaces(palaces):
    for palace in palaces:
        for field in ("主星", "辅星"):
            palace[field].sort(key=lambda row: row["星名"])
    return sorted(palaces, key=lambda p: BRANCHES.index(p["宫干支"][1]))


def project_native(case_id, track, native_data):
    """Select structural fields from one separately generated natal result."""
    if track == "bazi":
        chart = {"四柱": {p: native_data["sizhu"][p]["gan"] + native_data["sizhu"][p]["zhi"] for p in POSITIONS},
                 "大运": [{"起岁": e["start_age"], "起年": e["start_year"], "干支": e["ganzhi"]}
                        for e in native_data["dayun"][:8]]}
    elif track == "ziwei":
        palaces = []
        for p in native_data["十二宫"]:
            row = {"宫名": p["宫名"], "宫干支": p["宫干"] + p["宫支"], "身宫": p["是否身宫"],
                   "大限": [p["大限"]["起岁"], p["大限"]["止岁"]]}
            for field in ("主星", "辅星"):
                row[field] = [{"星名": s["名"], "亮度": s.get("庙陷", ""), "四化": s.get("四化", "")}
                              for s in p[field]]
            palaces.append(row)
        chart = {"五行局": native_data["五行局"], "十二宫": ordered_palaces(palaces)}
    else:
        raise ChartError("未知轨道")
    return make_view(case_id, track, chart)


def portable_bazi(case_id, birth):
    from importlib.metadata import version
    from lunar_python import Solar
    require(version("lunar-python") == "1.4.8", "本协议要求 lunar-python 1.4.8")
    dt = stated_time(birth)
    natal = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0).getLunar().getEightChar()
    natal.setSect(1)
    pillars = {p: getattr(natal, "get" + p.capitalize())() for p in POSITIONS[:3]}
    pillars["hour"] = natal.getTime()
    luck = natal.getYun(int(birth["gender"] == "male"), 1).getDaYun(9)
    chart = {"四柱": pillars, "大运": [{"干支": e.getGanZhi(), "起年": e.getStartYear(), "起岁": e.getStartAge()}
                                     for e in luck if e.getIndex() > 0]}
    return make_view(case_id, "bazi", chart)


IZTRO_ADAPTER = r"""
const fs = require('node:fs');
const {astro} = require('iztro');
if (require('iztro/package.json').version !== '2.6.5') throw Error('iztro 2.6.5 required');
const b = JSON.parse(fs.readFileSync(0,'utf8'));
const result = astro.bySolar(b.date, b.time, b.sex, true, 'zh-CN');
const stars = rows => rows.map(s => ({'星名':s.name, '四化':s.mutagen || '', '亮度':s.brightness || ''}));
const palaces = result.palaces.map(p => ({
  '宫名': p.name, '宫干支':p.heavenlyStem+p.earthlyBranch, '身宫':p.isBodyPalace,
  '主星': stars(p.majorStars), '辅星': stars(p.minorStars), '大限':p.decadal.range,
}));
process.stdout.write(JSON.stringify({'五行局':result.fiveElementsClass,'十二宫':palaces}));
"""


def portable_ziwei(case_id, birth, node_dir):
    dt = stated_time(birth)
    args = {"date": f"{dt.year}-{dt.month}-{dt.day}", "time": (dt.hour + 1) // 2,
            "sex": "男" if birth["gender"] == "male" else "女"}
    run = subprocess.run(["node", "-e", IZTRO_ADAPTER], input=json.dumps(args).encode(), capture_output=True,
                         cwd=node_dir, timeout=20, check=True)
    chart = json.loads(run.stdout)
    chart["十二宫"] = ordered_palaces(chart["十二宫"])
    return make_view(case_id, "ziwei", chart)


def installed_pair(case_id, birth, contest_year):
    """Use separately installed CLI libraries. No part of their implementation is bundled."""
    from importlib.metadata import version
    from tempfile import TemporaryDirectory
    from mingli_cli.config import Config
    from mingli_cli.tools import ToolRegistry
    require(version("mingli-agent-cli") == "0.4.0" and version("ziwei-cli") == "0.1.0"
            and version("lunar-python") == "1.4.8" and version("sxtwl") == "2.0.7",
            "排盘依赖版本与本地参考版本不一致")
    require(bounded_int(contest_year, 1500, 2500), "缺少参考年")
    selected = stated_time(birth)
    args = dict(birth_time=selected.strftime("%Y-%m-%d %H:%M"),
                gender=int(birth["gender"] == "male"), sect=1)
    with TemporaryDirectory(prefix="mingli-chart-") as folder:
        registry = ToolRegistry(Config(Path(folder)))
        bazi = registry.call("bazi_natal", {**args, "detail": "full"})["data"]
        ziwei = registry.call("ziwei_natal", {**args, "detail": "compact", "target_year": contest_year})["data"]
    return project_native(case_id, "bazi", bazi), project_native(case_id, "ziwei", ziwei)


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def read_view(root, case_id, track):
    """Read one file, bound to the trusted organizer index stored on the same private volume."""
    require(case_id_ok(case_id) and track in TRACKS, "命例编号或轨道无效")
    root = Path(root)
    manifest = json.loads((root / "index.json").read_bytes())
    expected = manifest["views"][case_id][track]
    raw = (root / track / f"{case_id}.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, "净盘文件摘要不符")
    return validate_view(json.loads(raw), case_id, track)


def tool_call(root, case_id, track, tool, arguments):
    require(track in TRACKS and tool in TOOL_ALLOWLIST[track] and arguments == {}, "该轨道未开放此项调用")
    return read_view(root, case_id, track)


def build_chart_directory(cases, output, node_dir=None, engine="portable"):
    """Build organizer-only portable charts from the local cases.jsonl. No model dispatch."""
    require(engine in ("portable", "mingli-cli"), "未知引擎")
    output = Path(output)
    require(not output.exists() or not any(output.iterdir()), "请选择空输出目录")
    for track in TRACKS:
        (output / track).mkdir(parents=True)
    seen, views, skipped = set(), {}, {}
    for case in cases:
        cid = case["case_id"]
        require(case_id_ok(cid) and cid not in seen, "命例编号无效或重复")
        seen.add(cid)
        profile = case["profile"]
        birth = {**profile["birth"], "gender": profile["gender"]}
        if any(birth.get(k) is None for k in ("year", "month", "day", "hour", "minute")):
            skipped[cid] = "missing_date_or_time"
            continue
        if engine == "mingli-cli":
            b, z = installed_pair(cid, birth, case["year"])
        else:
            b, z = portable_bazi(cid, birth), portable_ziwei(cid, birth, node_dir)
        views[cid] = {}
        for track, result in (("bazi", b), ("ziwei", z)):
            raw = json_bytes(result)
            (output / track / f"{cid}.json").write_bytes(raw)
            views[cid][track] = hashlib.sha256(raw).hexdigest()
    name = "lunar-python/1.4.8 + iztro/2.6.5" if engine == "portable" else "mingli-agent-cli/0.4.0"
    manifest = dict(engine=name, views=views, skipped=skipped)
    (output / "index.json").write_bytes(json_bytes(manifest))
    return manifest


def main():
    parser = argparse.ArgumentParser(description="使用本地出生资料生成分轨净盘")
    parser.add_argument("--cases", type=Path, required=True, help="主办方本地 cases.jsonl")
    parser.add_argument("--output", type=Path, required=True, help="本地空目录")
    parser.add_argument("--node-dir", type=Path, default=Path.cwd(), help="已安装 iztro 的 npm 项目目录")
    parser.add_argument("--engine", choices=("portable", "mingli-cli"), default="portable")
    args = parser.parse_args()
    with args.cases.open(encoding="utf-8") as source:
        result = build_chart_directory((json.loads(line) for line in source if line.strip()), args.output, args.node_dir, args.engine)
    print(json.dumps({"paired_cases": len(result["views"]), "missing": len(result["skipped"])}))


if __name__ == "__main__":
    main()
