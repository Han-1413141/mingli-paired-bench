"""Build the public systems index from regional registers and accepted reviews."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "data/sources"
REGISTER = SOURCES / "coverage-review-register.json"
INDEX = SOURCES / "coverage-review-index.json"
BROWSER = ROOT / "docs/coverage-index.md"
REGIONS = {
    "east-asia": "东亚",
    "south-asia": "南亚、东南亚和藏地",
    "global": "欧洲、中东、非洲、美洲和近现代流派",
}
KINDS = {"family": "体系家族", "method": "具体方法", "branch": "分支或地方版本", "collection": "文献或并列条目"}
STAGES = {"reference": "资料已登记", "frozen": "已有闭卷题包", "handoff": "首盘已交调度",
          "attempted": "提交状态待确认", "running": "已提交，等待终答", "technical": "已提交，技术中断", "received": "至少一盘已收完整终答"}
ATTEMPT_STATES = {"length", "content_filter", "interrupted", "provider_failure", "in_progress", "unconfirmed", "pre_submission_failure"}
RELATIONS = {"branch_of": "所属传统", "regional_variant": "地方版本所本", "shares_concepts": "共享概念",
             "compare": "参照比较", "associated": "相关", "source_overlap": "来源交叉"}
CALCULATION = {"documented":"资料已录","specified":"规则已说明","implemented":"已有计算实现","verified":"计算结果已核对"}
SLUG = re.compile(r"[A-Za-z0-9][-A-Za-z0-9_.]*\Z")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def fingerprint(path, prefix_bytes=None):
    with path.open("rb") as stream:
        data = stream.read() if prefix_bytes is None else stream.read(prefix_bytes)
    if prefix_bytes is not None:
        require(len(data) == prefix_bytes, f"证据长度不足 {path.name}")
    return hashlib.sha256(data).hexdigest()


def public_source_fingerprint(path):
    """Match the LF bytes that .gitattributes stores in the public repository."""
    content = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def require(test, message):
    if not test:
        raise ValueError(message)


def checked_uid(group, original):
    require(isinstance(group,str) and isinstance(original,str) and SLUG.fullmatch(group) and SLUG.fullmatch(original),
            f"条目 ID 有误 {group}/{original}")
    return f"{group}:{original}"


def bibliography(refs, location):
    seen = set()
    for ref in refs:
        url = urlsplit(ref["url"])
        require(url.scheme in {"http","https"} and url.hostname and ref["title"], f"来源链接有误 {location}")
        require(ref["id"] not in seen, f"来源 ID 重复 {location}/{ref['id']}")
        seen.add(ref["id"])
    return [{key: r[key] for key in ("id","title","url","role") if key in r} for r in refs]


def add_review(row, change, origin):
    if origin not in row["review_sources"]:
        row["review_sources"].append(origin)
    for key in ("aliases","related","conditions","sources","influence"):
        for entry in change.get(key,[]):
            if entry not in row[key]:
                row[key].append(entry)
    if change.get("note") and change["note"] != row["note"]:
        if row["note"]:
            row["previous_notes"].append(row["note"])
        row["note"] = change["note"]
    for key in ("kind","calculation"):
        if key in change:
            row[key] = change[key]


def execution_counts(condition):
    execution = condition["execution"]
    models = execution["planned_models"]
    cases = execution["planned_cases"]
    planned = {(model,case) for model in models for case in cases}
    complete = condition["completed_cases"]
    attempts = execution["other_attempts"]
    slots = [(r["model"],r["case"]) for r in [*complete,*attempts]]
    require(len(models)==len(set(models)) and len(cases)==len(set(cases))==6, "香港卷登记模型或命例重复")
    require(len(slots)==len(set(slots)) and set(slots)<=planned, "收件重复或超出登记范围")
    states = Counter(r["status"] for r in attempts)
    require(states.keys()<=ATTEMPT_STATES, "未知的派发状态")
    sent = len(complete) + sum(states[key] for key in ("interrupted", "provider_failure", "length", "content_filter", "in_progress"))
    unsubmitted = len(planned)-sent-states["unconfirmed"]
    return {"planned":len(planned), "submitted":sent, "completed":len(complete),
            "length":states["length"], "content_filter":states["content_filter"],
            "interrupted":states["interrupted"], "provider_failure":states["provider_failure"],
            "in_progress":states["in_progress"], "unconfirmed":states["unconfirmed"],
            "unsubmitted":unsubmitted, "pre_submission_failure":states["pre_submission_failure"]}


def run_proofs(completed, attempts):
    evidence = [p for row in completed for p in (row["receipt"], row["answer"])]
    evidence.extend(row["evidence"] for row in attempts)
    return evidence


def local_proofs(condition):
    evidence = list(condition["proofs"].values())
    execution = condition["execution"]
    evidence.extend(execution["registration_proofs"])
    evidence.extend(run_proofs(condition["completed_cases"], execution["other_attempts"]))
    return evidence


def build():
    register = read(REGISTER)
    rows, files, source_notes = {}, {}, []
    conditions = dict(register["conditions"])
    for group in REGIONS:
        path = SOURCES / f"systems-{group}.json"
        document = read(path)
        files[path.name] = public_source_fingerprint(path)
        lookup = {r["id"]: r for r in document.get("references", document.get("sources", []))}
        classes = [ (i,k) for k,ids in register["classes"][group].items() for i in ids ]
        kind_by_id = dict(classes)
        require(len(kind_by_id)==len(classes) and set(kind_by_id)=={r["id"] for r in document["systems"]},
                f"层级标注与原 ID 不一致 {group}")
        for source in document["systems"]:
            original = source["id"]
            uid = checked_uid(group, original)
            require(uid not in rows, f"原 ID 重复 {uid}")
            input_fields = source.get("input") or " ".join(source[k] for k in ("calendar","place_and_clock","sex_or_extra"))
            refs = source.get("reference_ids", source.get("sources", []))
            rows[uid] = {"uid":uid, "id":original, "register":group, "origin":path.name,
                         "name":source["name"], "kind":kind_by_id[original], "region":source["region"],
                         "input":input_fields, "assessment":source.get("assessment") or source.get("scoring"),
                         "sources":bibliography([lookup[r] for r in refs], uid),
                         "aliases":[], "related":[], "conditions":[], "influence":[], "calculation":None,
                         "note":"", "previous_notes":[], "review_sources":[]}
    for uid, change in register["annotations"].items():
        if uid in rows:
            add_review(rows[uid],change,REGISTER.name)
    original_uids = set(rows)
    files[REGISTER.name] = public_source_fingerprint(REGISTER)
    as_of = [register["as_of"]]
    for path in sorted(SOURCES.glob("coverage-review-decisions*.json")):
        decision = read(path)
        require(decision["schema"] == "system-coverage-decisions/1", f"判读格式有误 {path}")
        files[path.name] = public_source_fingerprint(path)
        as_of.append(decision["as_of"])
        for record in decision.get("public_source_notes",[]):
            require(record.get("subject") and record.get("note") and record.get("sources"),f"独立资料说明缺字段 {path}")
            source_notes.append({**record,"origin":path.name,"sources":bibliography(record["sources"],path)})
        for condition,record in decision.get("conditions",{}).items():
            conditions[condition] = record
        for entry in decision.get("additions",[]):
            row = dict(entry)
            uid = checked_uid(row["register"],row["id"])
            require(uid not in rows, f"新增 ID 已存在 {uid}")
            for field in ("name","kind","region","input","assessment","sources"):
                require(row.get(field), f"新增少字段 {uid}/{field}")
            row.update(uid=uid, origin=path.name)
            for key in ("aliases","related","conditions","influence","previous_notes","review_sources"):
                row.setdefault(key,[])
            row.setdefault("calculation",None)
            row.setdefault("note","")
            rows[uid] = row
        for change in decision.get("updates",[]):
            require(change["uid"] in rows, f"补充对象不存在 {change['uid']}")
            add_review(rows[change["uid"]],change,path.name)
    for uid in register["annotations"].keys() - original_uids:
        add_review(rows[uid],register["annotations"][uid],REGISTER.name)

    for uid,row in rows.items():
        require(row["kind"] in KINDS, f"条目层级有误 {uid}")
        require(row["sources"], f"缺少来源 {uid}")
        row["sources"] = bibliography(row["sources"],uid)
        source_ids = {ref["id"] for ref in row["sources"]}
        for claim in row["influence"]:
            require(claim.get("claim") and claim.get("source_ids") and set(claim["source_ids"]) <= source_ids,
                    f"影响证据缺内容或引用 {uid}")
        calc = row["calculation"]
        if calc:
            require(calc["status"] in CALCULATION and calc.get("note") and calc.get("source_ids")
                    and set(calc["source_ids"]) <= source_ids, f"计算证据缺内容或引用 {uid}")
        require(all(isinstance(a,str) and a.strip() for a in row["aliases"]),f"别名有误 {uid}")
        for link in row["related"]:
            require(link["type"] in RELATIONS and link["target"] in rows and link["target"]!=uid, f"关联有误 {uid}")
        require(all(c in conditions for c in row["conditions"]),f"未知施测条件 {uid}")
    controls = register.get("controls",{})
    for key,condition in {**conditions,**controls}.items():
        stage = condition["status"]
        require(stage in STAGES, f"进度无效 {key}")
        guide = Path(condition["public_guide"])
        require(not guide.is_absolute() and ".." not in guide.parts and (ROOT/guide).is_file(), f"指南不存在 {key}")
        proofs = condition["proofs"]
        if stage != "reference":
            require("protocol" in proofs, f"缺闭卷登记 {key}")
        if stage == "received":
            require({"receipt","answer"} <= proofs.keys(), f"缺真实回执或终答 {key}")
        completions = condition.get("completed_cases",[])
        slots = [(r["model"],r["case"]) for r in completions]
        require(len(slots)==len(set(slots)),f"重复同模型同盘终答 {key}")
        if completions:
            require(stage=="received",f"收件状态不一致 {key}")
        condition["execution"]["counts"] = execution_counts(condition)
        for proof in local_proofs(condition):
            path = Path(proof["path"])
            require(not path.is_absolute() and ".." not in path.parts and re.fullmatch("[0-9a-f]{64}",proof["sha256"]),
                    f"证据定位有误 {key}")
    return {"schema":"system-coverage-index/1","as_of":max(as_of),"inputs_sha256":files,
            "original_rows":sum(sum(map(len,classes.values())) for classes in register["classes"].values()),
            "total_rows":len(rows),"kinds":KINDS,"stages":STAGES,"condition_evidence":conditions,
            "controls":controls,"receipt_snapshot":register["receipt_snapshot"],
            "receipt_snapshot_iso":register["receipt_snapshot_iso"],
            "account_stop":register["account_stop"],"separate_makeup":register["separate_makeup"],
            "separate_suites":register["separate_suites"],
            "source_notes":source_notes,"rows":list(rows.values())}


def cell(text):
    return str(text).replace("|","／").replace("\n"," ")


def anchor(uid):
    return "sys-"+uid.replace(":","-")


def doc(index):
    entries = index["rows"]
    conditions = index["condition_evidence"]
    counts = Counter(e["kind"] for e in entries)
    received_conditions = [item for item in conditions.values() if item.get("completed_cases")]
    full_answers = sum(len(item["completed_cases"]) for item in received_conditions)
    totals = Counter()
    for item in conditions.values():
        totals.update(item["execution"]["counts"])
    class_names = {"content_filter": "内容过滤", "length": "达到长度上限", "in_progress": "在途",
                   "provider_failure": "服务端失败", "unconfirmed": "提交未确认",
                   "interrupted": "流中断", "pre_submission_failure": "提交前中断"}
    lines=["# 术数普查索引","",
           f"截至 {index['as_of']}，三份地区原表共有 {index['original_rows']} 行，当前索引共 {len(entries)} 行。按每行在原表中的主要用途，分为"+
           "、".join(f"{label} {counts[key]} 行" for key,label in KINDS.items())+"。同一传统可以有多个分支，一行馆藏也可以记录多种实践。条目数不能当作已制成试卷的方法数。",
           "", "可以直接搜索中文名或当地名称。每项附有来源，并列出排盘或出题需要哪些资料。", "",
           "| 想查哪一类 | 直接打开条目 |", "|---|---|",
           "| 中国传统命理 | [八字](#sys-east-asia-EA01)、[紫微斗数](#sys-east-asia-EA02)、[七政四余](#sys-east-asia-EA03)、[生肖年命](#sys-east-asia-birth-year-animal)、[铁板神数](#sys-east-asia-EA06)、[奇门终身局](#sys-east-asia-EA07) |",
           "| 亚洲各地的出生盘 | [韩国唐四柱](#sys-east-asia-EA08)、[日本九星气学](#sys-east-asia-EA11)、[印度本命占星](#sys-south-asia-parashari)、[藏地年命](#sys-south-asia-tibetan_natal)、[泰国七数法](#sys-south-asia-thai_seven_numbers) |",
           "| 西洋占星与现代生日法 | [西洋本命占星](#sys-global-psych)、[报刊太阳星座](#sys-global-sun-sign-columns)、[人类图](#sys-global-hd)、[Gene Keys](#sys-global-gene)、[生命灵数](#sys-global-numeric)、[命运矩阵](#sys-global-ladini) |",
           "| 美洲、非洲及太平洋地区的传统 | [玛雅圣历](#sys-global-maya)、[纳瓦历日](#sys-global-nahua)、[马达加斯加 vintana](#sys-global-vintana)、[夏威夷出生天象](#sys-global-hawaii-omen) |",
           "| 占问、姓名、合婚及风水 | [六爻](#sys-other-inputs-najia)、[塔罗](#sys-other-inputs-tarot)、[Ifá](#sys-other-inputs-ifa)、[姓名笔画](#sys-other-inputs-wuge)、[合婚](#sys-other-inputs-cn-match)、[玄空飞星](#sys-other-inputs-flying) |", "",
           "想找真实卦例、抽牌记录或起问时刻，可以查[占卜试卷与术数对照](divination-crosswalk.md)。其中列出另一个公开题库收录的原案、可做同案重排的方法，以及能与参赛者直接比较的题目。", "",
           "## 香港六例的试卷与实测进度", "",
           "香港六例沿用同一批 30 道经历题。每个配置分别核对冻结题包、原生完成回执和同盘终答。显式弃答也计为收件。同一人的同一道题在不同卷出现，仍按一道原题统计。", "",
           "Step-5 已收齐 18 种盘面或生日算法的六例答卷。[完整逐题成绩、独立补测和余下缺答](step-hk30-six-case-results.md)。下面保留开跑时的首答快照，方便核对各组早期的实际回包。", "",
           f"截至 {index['receipt_snapshot']}，{len(conditions)} 种有盘或生日算法的条件共登记 {totals['planned']} 个模型与命盘组合，已确认提交 {totals['submitted']} 个。其中 {len(received_conditions)} 种条件收到完整首答，共 {full_answers} 盘，每盘五题。无盘对照和技术补测单列。","",
           f"OpenAI 账户因余额耗尽于 {index['account_stop']['at']}停止派发 Astra。表中每盘只统计第一次尝试，已提交含完整首答及有服务端收件证据的其他状态。未取得服务端收件证据的尝试列入“提交未确认”。“未派”包括有记录证实在提交前中断的 {totals['pre_submission_failure']} 盘。","",
           "|具体配置|登记盘次|已提交|完整首答|流中断|服务端失败|内容过滤|长度上限|在途|提交未确认|未派|依据|","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for item in conditions.values():
        counts = item["execution"]["counts"]
        numbers = "|".join(str(counts[key]) for key in ("planned","submitted","completed","interrupted","provider_failure","content_filter","length","in_progress","unconfirmed","unsubmitted"))
        lines.append(f"|{cell(item['name'])}|{numbers}|{cell(item.get('note',''))} [方法或规约](../{item['public_guide']})|")
    numbers = "|".join(str(totals[key]) for key in ("planned","submitted","completed","interrupted","provider_failure",
                                                    "content_filter","length","in_progress","unconfirmed","unsubmitted"))
    lines.append(f"|**合计**|{numbers}|香港六例，有盘或生日算法|")
    makeup = index["separate_makeup"]
    completed = makeup["completed_cases"]
    if completed:
        records = "、".join(f"{r['model']} {r['case']}" for r in completed)
        first_cases = "、".join(r["case"] for r in conditions["qizheng"]["completed_cases"] if r["model"] == "step-5")
        lines.extend(["", f"**七政四余技术补测**　{records} 补测收齐五题终答。首答仍计流中断。"
                           f"该补测单列。Step-5 另在 {first_cases} 收齐首答，已计入上表。"])
    for control in index["controls"].values():
        n = len(control.get("completed_cases",[]))
        count=control["execution"]["counts"]
        lines.extend(["",f"**{cell(control['name'])}** 沿用相同六例和 30 道题，另登记 {count['planned']} 盘次，已提交 {count['submitted']} 盘，完整终答 {n} 盘（{5*n} 个作答题位），未派 {count['unsubmitted']} 盘。[对照设计](../{control['public_guide']})"])
    lines.extend(["","### 冠军同题的独立试卷","",
                  "85 题卷含 17 例，100 题卷含 20 例。下表列出同一时点已有尝试的盘。85 题续测沿用原卷余下的 16 例，两个阶段共用同一批题。所有盘次均在上述香港六例之外。","",
                  "|试卷与阶段|配置|收齐五题终答|其他尝试|","|---|---|---|---|"])
    suite_names = {"birth85": "85 题首阶段", "birth85_followup": "85 题续测", "date100": "100 题"}
    track_names = {"qizheng_moira_range":"七政四余范围盘", "human_design":"人类图",
                   "date_no_chart":"无盘", "modern_life_path":"生命灵数", "modern_cardology":"Cardology 生日牌",
                   "modern_ladini":"Ladini 命运矩阵"}
    for suite, group in index["separate_suites"].items():
        for track, progress in group["tracks"].items():
            answers = "、".join(row["case"] for row in progress["completed_cases"])
            attempts = "、".join(f"{row['case']} {class_names[row['status']]}" for row in progress["other_attempts"])
            if answers or attempts:
                lines.append(f"|{suite_names[suite]}|{track_names[track]}|{answers or '—'}|{attempts or '—'}|")
    lines.extend(["","[七政四余](#sys-east-asia-EA03) 的进度只覆盖上表的 Moira 版本。[人类图](#sys-global-hd) 的双时点盘也已具备独立计算校验。两项的闭卷进度与收件证据分别登记。","",
                  "## 地区条目","","资料已登记表示本次索引只列到文献或方法来源。已有闭卷题包表示已留存成套试题和规则。首盘已交调度与已收完整终答分别登记。",""])
    groups = list(dict.fromkeys(r["register"] for r in entries))
    for group in groups:
        group_rows=[r for r in entries if r["register"]==group]
        group_title = "另需场址、起问、观测、姓名或双人资料" if group=="other-inputs" else REGIONS.get(group,group)
        lines.extend([f"### {group_title}（{len(group_rows)} 项）","",
                      "|原 ID|名称、别名与关联|层级|地区与输入|本项目闭卷进度|来源|","|---|---|---|---|---|---|"])
        for r in group_rows:
            names = cell(r["name"])
            aliases = [a for a in r["aliases"] if a != r["name"]]
            if aliases: names += "<br>又称 "+"、".join(map(cell,aliases))
            for rel in r["related"]:
                names += f"<br>{RELATIONS[rel['type']]} [{cell(rel['target'].split(':')[1])}](#{anchor(rel['target'])})"
            if r["note"]: names += "<br>"+cell(r["note"])
            links = " ".join(f"[{cell(ref['id'])}](<{ref['url']}>)" for ref in r["sources"])
            origin_label = "原表" if r["origin"].startswith("systems-") else "补查"
            links = f"[{origin_label}](../data/sources/{r['origin']}) " + links
            for review in r["review_sources"]:
                if review.startswith("coverage-review-decisions") and review != r["origin"]:
                    links += f" [补注](../data/sources/{review})"
            calc = r["calculation"]
            if calc:
                names += f"<br>{CALCULATION[calc['status']]}。{cell(calc['note'])}（{'、'.join(calc['source_ids'])}）"
            for claim in r["influence"]:
                names += f"<br>{cell(claim['claim'])}（{'、'.join(claim['source_ids'])}）"
            status = "<br>".join(f"{cell(conditions[c]['name'])} · {STAGES[conditions[c]['status']]}" for c in r["conditions"]) or STAGES["reference"]
            lines.append(f'|<a id="{anchor(r["uid"])}"></a>{r["id"]}|{names}|{KINDS[r["kind"]]}|{cell(r["region"])}。{cell(r["input"])}|{status}|{links}|')
        lines.append("")
    if index["source_notes"]:
        lines.extend(["## 独立研究及相邻资料","","|主题|研究对象与结果|引用|","|---|---|---|"])
        for record in index["source_notes"]:
            links = " ".join(f"[{cell(ref['id'])}](<{ref['url']}>)" for ref in record["sources"])
            lines.append(f"|{cell(record['subject'])}|{cell(record['note'])}|{links}|")
        lines.append("")
    lines.extend(["## 重建与补充","","从仓库根目录运行 `python scripts/build_system_coverage.py` 生成[统一 JSON 索引](../data/sources/coverage-review-index.json)和本页。使用 `--check` 比较生成内容。持有本地研究原件时，`--verify-local 本地研究目录` 可核对已登记证据的 SHA-256。","",
                  f"要从本地原件复核此截止时点，可运行 `python scripts/build_system_coverage_snapshot.py --local-root <研究目录> --ledger <账本文件> --as-of {index['receipt_snapshot_iso']} --check`。在途盘保存服务端回执日志对应字节数及 SHA-256，以便在日志继续写入后核对。","",
                  "原表、层级标注和接受的补充均列在 JSON 的输入指纹中。原始补查保留各自格式，经过筛选后才写入公开判读文件。新增行需有原 ID、资料来源和输入，同义名用 aliases，相关但不同的方法用 related。闭卷进度保存在 condition_evidence，真实收件须同时登记原生回执和终答的指纹。"])
    return "\n".join(lines)+"\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="核对已生成文件")
    parser.add_argument("--verify-local",type=Path,help="核对树外证据的研究目录")
    args=parser.parse_args()
    index=build()
    if args.verify_local:
        evidence = [index["account_stop"]["proof"], index["separate_makeup"]["proof"]]
        makeup = index["separate_makeup"]
        evidence.extend(run_proofs(makeup["completed_cases"], makeup["other_attempts"]))
        for suite in index["separate_suites"].values():
            evidence.append(suite["proof"])
            for track in suite["tracks"].values():
                evidence.extend(run_proofs(track["completed_cases"], track["other_attempts"]))
        for condition in [*index["condition_evidence"].values(),*index["controls"].values()]:
            evidence.extend(local_proofs(condition))
        for proof in evidence:
            require(fingerprint(args.verify_local/proof["path"], proof.get("prefix_bytes"))==proof["sha256"],f"证据指纹不符 {proof['path']}")
    outputs={INDEX:json.dumps(index,ensure_ascii=False,indent=2)+"\n",BROWSER:doc(index)}
    for path,content in outputs.items():
        if args.check:
            require(path.read_text(encoding="utf-8")==content,f"产物需重建 {path.name}")
        else:
            path.write_text(content,encoding="utf-8",newline="\n")
    print(f"{index['original_rows']} original rows, {index['total_rows']} indexed, {len(index['condition_evidence'])} test configurations")


if __name__=="__main__":
    main()
