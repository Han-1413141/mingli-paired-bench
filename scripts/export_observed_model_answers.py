"""Export existing blind intakes. Offline: no provider client, prompts or answer key."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re

REPO = Path(__file__).resolve().parents[1]
MAX_MODELS = ("gpt-6.2-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-luna")
# First intake snapshot. Ongoing host collections after this time belong in a new release.
HOST_CUTOFF = datetime.fromisoformat("2026-12-11T17:40:00+08:00").timestamp()
HOSTS = {"step_code", "codex", "dsh"}
PHASES = ("first", "technical_makeup_v1", "technical_presend_recovery_v1", "service_only")
TOOL_NAMES = {"bazi_natal","bazi_dayun","bazi_liunian","bazi_liuyue","bazi_view","ziwei_natal",
              "ziwei_daxian","ziwei_liunian","ziwei_liuyue","ziwei_liunian_view","ziwei_liuyue_view","run_python"}


def load(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))


@lru_cache(maxsize=None)
def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def no_dupes(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def choices_only(value, ids):
    """Allow only the five displayed choices, anonymous ordinals and fixed field names."""
    if not isinstance(value, dict):
        return None
    if set(value) == {"answers"} and isinstance(value["answers"], list):
        entries = value["answers"]
        if not all(isinstance(r, dict) and set(r) == {"id", "answer"}
                   and type(r["id"]) is int for r in entries):
            return None
        answers = {str(r["id"]): r["answer"] for r in entries}
        if len(answers) != len(entries):
            return None
    else:
        answers = value
    order = ids if set(answers) == set(ids) else [str(i) for i in range(1, len(ids) + 1)]
    if set(answers) != set(order) or not all(isinstance(a, str) and re.fullmatch("[A-EX]", a) for a in answers.values()):
        return None
    return [answers[k] for k in order]


class Export:
    def __init__(self, args):
        self.study, self.local, self.receipts = args.study, args.local, args.receipts
        self.root = args.out
        self.judge = args.study / "_judge_private/champion555_scored"
        self.registry = defaultdict(set)
        self.rows, self.blobs = [], {}
        self.calls = []
        self.pin = {}
        self.ids = defaultdict(list)
        self.items = {}
        self.scope = set()
        for line in (REPO / "data/indices/items.jsonl").read_bytes().splitlines():
            item = json.loads(line)
            self.items[item["item_id"]] = item
            self.ids[item["case_id"]].append(item["item_id"])
            if item["champion100"]:
                self.scope.add(item["case_id"])
        for ids in self.ids.values():
            ids.sort(key=lambda q: self.items[q]["question_no"])

    def ref(self, path):
        if path is None:
            return None
        result = digest(path)
        self.registry[result].add(str(path.resolve()))
        return result

    def store_final(self, path, field, ids, choices):
        """Keep whole files only when the *entire* byte stream passes the schema."""
        if not path or not path.is_file():
            return None
        source = self.ref(path)
        if field and field.startswith("host_stream.final"):
            parts = [e["value"]["text"] for e in map(json.loads,path.read_bytes().splitlines())
                     if e["kind"] == "host_stream" and e["value"].get("type") == "final"]
            require(len(parts)==1,"expected one adjudicated host final")
            data = parts[0].encode("utf-8")
        elif field and field.startswith("text_fragments.round."):
            number = int(field.split(".")[-1])
            fragments = [e["value"]["parts"] for e in map(json.loads,path.read_bytes().splitlines())
                         if e["kind"] == "text_fragments" and e["round"] == number]
            require(len(fragments)==1,"expected one final provider stream")
            data = "".join(part["text"] for part in fragments[0]).encode("utf-8")
        else:
            data = path.read_bytes() if not field else load(path)[field].encode("utf-8")
        text = data.decode("utf-8-sig")
        decoder = json.JSONDecoder(object_pairs_hook=no_dupes)
        # A validated trailing JSON block can be preserved when the original also has prose.
        for match in re.finditer(r"\{", text):
            try:
                obj, end = decoder.raw_decode(text, match.start())
            except (ValueError, RecursionError):
                continue
            if choices_only(obj, ids) != choices:
                continue
            if text[end:].strip() not in ("", chr(96)*3):
                continue
            whole = not text[:match.start()].strip() and not text[end:].strip()
            raw = data if whole else text[match.start():end].encode("utf-8")
            if not re.fullmatch(rb'[A-Za-z0-9 \n\r\t,:{}\[\]"]+', raw):
                continue
            sha = sha256(raw).hexdigest()
            self.blobs[sha] = raw
            kind = ("whole_file" if not field else "verbatim_field") if whole else "verbatim_json_fragment"
            if whole and field and field.startswith("text_fragments.round."):
                kind = "verbatim_stream_text"
            return {"kind": kind, "sha256": sha, "container_sha256": source, "field": field}
        return None

    def add_case(self, suite, model, effort, condition, host, phase, case, statuses, source,
                 score=None, hits=None, raw_source=None, final=None, field=None, terminal=None):
        ids = self.ids[case]
        require(set(statuses) == set(ids) and len(ids) == 5, f"case item mismatch {suite}/{condition}/{case}")
        reference = self.store_final(final, field, ids, [
            statuses[q][1] if statuses[q][0] == "answered" else "X" if statuses[q][0] == "abstain" else None for q in ids
        ])
        for position, question in enumerate(ids, 1):
            status, choice = statuses[question]
            require(status in {"answered","interrupted","unconfirmed","abstain","refused","not_submitted",
                               "invalid","missing_item","no_intake_in_snapshot","provider_error","abstained"},
                    f"unexpected status {status}")
            letters = "ABCDE"[:self.items[question]["option_count"]]
            require((status == "answered" and choice in list(letters)) or
                    (status != "answered" and choice is None), f"invalid choice {case}/{question}")
            self.rows.append(dict(suite=suite, model=model, effort=effort, condition=condition, host=host,
                phase=phase, case_id=case, question_id=question, position=position, status=status, choice=choice,
                scored=score is not None, hit=hits.get(question) if hits else None,
                intake_sha256=self.ref(source), scoring_source_sha256=self.ref(score),
                case_source_sha256=self.ref(raw_source), terminal_source_sha256=self.ref(final),
                terminal_state=terminal, public_final=reference))

    def champion(self):
        max_root = self.receipts / "直连追加-四模型最高档"
        high_root = self.receipts / "作者型号/官方API-gpt-6-astra-high"
        main = [(m, "max", "self_cli", self.judge/f"{m}_self_cli_max_r1_human100") for m in MAX_MODELS]
        main += [("gpt-6-astra", "high", arm, self.judge/f"gpt6_high_{group}_human100")
                 for arm, group in [("self_cli","pair"), ("no_self_cli_python","pair"), ("self_cli_optimized","gepa")]]
        for model, effort, arm, folder in main:
            blind = folder/f"{arm}-blind.json"
            grade = folder/f"{arm}-hits.json"
            statuses = {r["question_id"]: (r["status"], r["model_choice"]) for r in load(blind)["rows"]}
            rated = load(grade)
            require(all(statuses[r["question_id"]] == (r["status"],r["model_choice"]) for r in rated), "graded choice differs")
            hits = {r["question_id"]:r["hit"] for r in rated}
            require(set(statuses) == set(hits) and len(hits) == 100,"incomplete first pass")
            for case in sorted(self.scope):
                location = (max_root/model/arm/case if effort == "max" else high_root/"attempts"/case/arm/"r1")
                answers = {q:statuses[q] for q in self.ids[case]}
                self.direct_case(model, effort, arm, "first", case, answers, blind, grade, hits, location)
            if arm == "no_self_cli_python":
                continue
            makeup = (self.judge/f"{model}_self_cli_max_human100_makeup" if effort == "max" else
                      self.judge/(folder.name+"_makeup"))
            blind = makeup/"blind_review.json"
            value = load(blind)
            if effort == "max":
                follow = {r["question_id"]:(r["status"],r["model_choice"]) for r in value["rows"]}
                locations = {c:max_root/"technical-makeup-v1"/model/arm/c for c in self.scope}
            else:
                follow = value[arm] if arm == "self_cli" else value
                sub = "technical_makeup_human100_v1" if arm == "self_cli" else "technical_makeup_gepa_human100_v1"
                locations = {load(p)["case_id"]:p.parent for p in (high_root/sub).glob("attempts/*/answer.json")}
            # Some official records persist only aggregate scores. Preserve those distinctions.
            grade = makeup/"summary.json"
            hits = None
            if arm == "self_cli_optimized":
                grade = makeup/"hits.json"
                hits = {k:v[1] for k,v in load(grade).items()}
            for case in sorted({self.items[q]["case_id"] for q in follow}):
                answers = {q:follow[q] for q in self.ids[case]}
                require(all(statuses[q][0] != "answered" for q in answers),"makeup replaced a valid first answer")
                self.direct_case(model, effort, arm, "technical_makeup_v1", case, answers, blind, grade, hits, locations[case])
        folder = self.study/"benchmark555/ziwei/human100_score"
        blind, grade = folder/"blind-intake.json", folder/"summary.json"
        data = load(blind)
        require(digest(blind) == load(grade)["blind_sha256"], "ziwei score source changed")
        for case, proof in data["proofs"].items():
            path = self.receipts/"紫微独立百题-Astra-max/launch"/proof["launch_id"]/"subject"
            answers = {q:data["blind"][q] for q in self.ids[case]}
            self.add_case("champion100","gpt-6.2-astra","max","ziwei_cli_only","official_api","first",
                          case,answers,blind,grade,raw_source=path/"submitted-answer.json",final=path/"stage-2.json",field="reply")
            self.tool_log(path.glob("work/registry_artifacts/*/tool_calls.jsonl"),"gpt-6.2-astra","max",
                          "ziwei_cli_only","official_api","first",case)

    def tool_log(self, paths, model, effort, arm, host, phase, case):
        sources=list(paths)
        require(len(sources)<=1,"ambiguous tool log")
        for source in sources:
            for line in source.read_bytes().splitlines():
                r=json.loads(line)
                require(r["name"] in TOOL_NAMES and type(r["sequence"]) is int and
                        type(r["ok"]) is bool and r["case_id"]==case, "unexpected tool metadata")
                self.calls.append(dict(suite="champion100",model=model,effort=effort,condition=arm,host=host,
                                       phase=phase,case_id=case,sequence=r["sequence"],tool=r["name"],
                                       success=r["ok"],log_sha256=self.ref(source)))

    def direct_case(self, model, effort, arm, phase, case, answers, blind, grade, hits, location):
        complete = (location/"answer.json").is_file()
        path = location/("answer.json" if complete else "failure.json")
        if complete:
            received = {r["question_id"]:r["model_choice"] for r in load(path)["predictions"]}
            require(received == {q:a[1] for q,a in answers.items()}, f"answer and blind intake differ {model}/{case}")
        final = location/"stage-2.txt"
        self.add_case("champion100",model,effort,arm,"official_api",phase,case,answers,blind,grade,hits,
                      path if path.is_file() else None, final if final.is_file() else None)
        self.tool_log(location.glob("work/registry_artifacts/*/tool_calls.jsonl"),model,effort,arm,"official_api",phase,case)

    def hong_kong(self):
        public = REPO/"data/sources/step-hk30-common-case.json"
        catalog = load(public)
        proof = catalog["score_sources"]["cohorts"]
        score = self.local/proof["path"]
        require(digest(score) == proof["sha256"],"HK30 cohort score changed")
        for group in catalog["completed_six_case_sets"]:
            arm = "qizheng_moira" if group["key"] == "qizheng" else "human_design"
            cohort = load(score)["groups"][arm]
            condition = next(c for c in catalog["conditions"] if c["key"] == group["key"])
            if arm == "qizheng_moira":
                receipt = self.local/condition["first"]["evidence"]["path"]
                require(digest(receipt) == condition["first"]["evidence"]["sha256"], "HK30 interrupted receipt differs")
                self.add_case("hong_kong30","step-5","max",arm,"official_api","first","C011",
                              {q:("interrupted",None) for q in self.ids["C011"]},receipt,terminal="interrupted")
            for case, refs in group["cases"].items():
                follow = case in group["makeup_cases"]
                stats = cohort["technical_makeup"] if follow else cohort["original_pilot"] if case=="C011" else cohort["cases"][case]
                path = self.local/refs["answer"]["path"]
                require(digest(path) == refs["answer"]["sha256"], "HK30 answer differs")
                recorded_item_hits = None
                grade_source = public
                if refs["score_source"] == "cohorts":
                    require(stats["answer_sha256"] == digest(path), "HK30 item score belongs to a different answer")
                    recorded_item_hits = stats["item_hits"]
                    grade_source = score
                receipt = self.local/refs["receipt"]["path"]
                require(digest(receipt) == refs["receipt"]["sha256"],"HK30 receipt differs")
                rows = load(path)["rows"]
                require([r["item_id"] for r in rows] == ["1","2","3","4","5"],"item order changed")
                answers = {q:(r["status"],r.get("choice")) for q,r in zip(self.ids[case],rows,strict=True)}
                self.add_case("hong_kong30","step-5","max",arm,"official_api",
                              "technical_makeup_v1" if follow else "first",case,answers,path,grade_source,recorded_item_hits,
                              raw_source=receipt,final=path.parent/"native/answer.txt")

    def step_grades(self):
        grades = {}
        for case in ("C005","C006"):
            folder = self.judge/f"step_hosts_{case}_pilot"
            blind = load(folder/"blind.json")["choices"]
            p = folder/"hits.json"
            for host, hits in load(p).items():
                grades["first",host,case]=(p,hits,blind[host])
        folder = self.judge/"step_hosts_matched_C006_C021"
        p = folder/"hits_C021.json"
        names = load(folder/"source_refs.json")["hosts"]
        blind = load(folder/"blind_C021.json")["submissions"]
        for alias, hits in load(p).items():
            choices = {r["question_id"]:r["model_choice"] for r in blind[alias]}
            grades["first",names[alias],"C021"]=(p,hits,choices)
        p = self.judge/"step5_first_C007_C008_C009/hits.json"
        for row in load(p):
            _,hits,choices = grades.setdefault(("first",row["host"],row["case_id"]),(p,{},{}))
            hits[row["question_id"]]=row["hit"]
            choices[row["question_id"]]=row["model_choice"]
        p = self.judge/"step_technical_and_service_20261211/summary.json"
        for kind, phase in [("technical_makeup","technical_makeup_v1"),("service_late_only","service_only")]:
            for c in load(p)[kind]["cells"]:
                # The unsubmitted Codex makeup was replaced by its registered presend recovery.
                key_phase = "technical_presend_recovery_v1" if kind=="technical_makeup" and c["host"]=="codex" else phase
                grades[key_phase,c["host"],c["case_id"]] = (p,None,None)
        return grades

    def step(self, lockfile):
        folder = self.study/"benchmark555/non_direct/human100/step/blind_intake"
        if lockfile.exists():
            self.pin = load(lockfile)
        else:
            for p in sorted(folder.glob("*/*/C*.json")):
                phase, host, name = p.relative_to(folder).parts
                if p.stat().st_mtime > HOST_CUTOFF or host not in HOSTS or phase not in PHASES:
                    continue
                # Register every revision. The latest adjudicated supplement takes precedence.
                self.pin[p.relative_to(folder).as_posix()] = digest(p)
        selected = {}
        for name, sha in self.pin.items():
            p = folder/name
            require(digest(p) == sha, f"changed host intake: {name}")
            self.ref(p)
            phase,host,_ = p.relative_to(folder).parts
            case = p.name.split(".")[0]
            require(case in self.scope and phase in PHASES and host in HOSTS, "unknown host slot")
            key = (phase,host,case)
            if key not in selected or len(p.suffixes)>len(selected[key].suffixes):
                selected[key]=p
            elif len(p.suffixes)==len(selected[key].suffixes):
                raise ValueError(f"ambiguous same-level host adjudication: {name}")
        grades = self.step_grades()
        for key,path in sorted(selected.items()):
            phase,host,case = key
            records = load(path)
            require((records["host"],records["case_id"]) == (host,case), "host or case mix-up")
            answers = {r["question_id"]:(r["status"],r["model_choice"]) for r in records["rows"]}
            grade,hits,graded_choices = grades.get(key,(None,None,None))
            if graded_choices is not None:
                require({q:a[1] for q,a in answers.items()} == graded_choices,"host intake differs from grade")
            final, field = None, None
            for ref in records.get("evidence",[]):
                if Path(ref["path"]).name == "final.json":
                    p = (path.parent/ref["path"]).resolve()
                    require(digest(p)==ref["sha256"],"host final changed")
                    final,field=p,"text"
                if records.get("adjudication") == "native_final_v1" and Path(ref["path"]).name == "events.jsonl":
                    p = (path.parent/ref["path"]).resolve()
                    require(digest(p)==ref["sha256"],"host event archive differs")
                    final,field=p,"host_stream.final.value.text"
            if phase == "service_only":
                final=folder.parent/"first"/host/case/"case/native/events.jsonl"
                require(digest(final)==records["original_events_sha256"],"late service final source changed")
                field=f"text_fragments.round.{records['source_round']}"
            self.add_case("champion100","step-5","max","self_cli",host,phase,case,answers,path,grade,hits,
                          final=final,field=field,
                          terminal=records.get("terminal_status",records.get("stage")))
            if phase != "service_only":
                root=folder.parent/phase
                case_dir=(root if phase=="first" else root/"cases")/host/case
                self.tool_log(case_dir.glob("case/native/tool_calls.jsonl"),"step-5","max","self_cli",host,phase,case)
        scope_source = REPO/"data/indices/items.jsonl"
        for host in HOSTS:
            for case in self.scope:
                if ("first",host,case) not in selected:
                    self.add_case("champion100","step-5","max","self_cli",host,"first",case,
                                  {q:("no_intake_in_snapshot",None) for q in self.ids[case]},None,
                                  raw_source=scope_source)

    def save(self, lockfile, private_index):
        columns = ["suite","model","effort","condition","host","phase","case_id","position"]
        self.rows.sort(key=lambda r:tuple(r[k] for k in columns))
        unique = {tuple(r[k] for k in columns) for r in self.rows}
        require(len(unique) == len(self.rows),"duplicate item for condition and phase")
        require(sum(r["suite"]=="champion100" and r["host"]=="official_api" and r["phase"]=="first"
                    for r in self.rows)==800,"champion coverage differs")
        require(sum(r["suite"]=="hong_kong30" for r in self.rows)==65,"HK30 coverage differs")
        for r in self.rows:
            if r["scored"] is False and r["status"] not in {"not_submitted","no_intake_in_snapshot","interrupted"}:
                r["scored"]=None  # unknown whether this intake has been graded elsewhere
        self.root.mkdir(parents=True,exist_ok=True)
        blobdir=self.root/"finals"
        blobdir.mkdir(exist_ok=True)
        for sha,data in self.blobs.items():
            (blobdir/f"{sha}.json").write_bytes(data)
        require({p.name for p in blobdir.glob("*.json")} == {s+".json" for s in self.blobs},"stale finals in output")
        out=self.root/"answers.jsonl"
        out.write_bytes(b"".join((json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n").encode() for r in self.rows))
        log=self.root/"tool-calls.jsonl"
        self.calls.sort(key=lambda r:tuple(r[k] for k in ["suite","model","effort","condition","host","phase","case_id","sequence"]))
        log.write_bytes(b"".join((json.dumps(r,separators=(",",":"))+"\n").encode() for r in self.calls))
        if not lockfile.exists():
            write_json(lockfile,self.pin)
        local_lock = self.root/"host-intake-lock.json"
        if local_lock.resolve() != lockfile.resolve():
            local_lock.write_bytes(lockfile.read_bytes())
        table = defaultdict(Counter)
        for r in self.rows:
            k = tuple(r[key] for key in ["suite","model","effort","condition","host","phase"])
            counts = table[k]
            counts["rows"]+=1
            counts[r["status"]]+=1
            if r["public_final"]:
                counts[r["public_final"]["kind"]]+=1
            if r["hit"] is not None:
                counts["with_item_grade"]+=1
        write_json(self.root/"manifest.json", dict(schema="observed-model-choices/1", unit="case/question/condition/phase",
            rows=len(self.rows), answers_sha256=digest(out), distinct_public_blobs=len(self.blobs),
            tool_calls=len(self.calls),tool_calls_sha256=digest(log),
            host_snapshot="2026-12-11T17:40:00+08:00", host_intake_lock_sha256=digest(lockfile),
            hk30_scoring_snapshot=load(REPO/"data/sources/step-hk30-common-case.json")["as_of"],
            counts=[dict(zip(["suite","model","effort","condition","host","phase"],k),counts=dict(c)) for k,c in sorted(table.items())]))
        if private_index:
            require(not private_index.resolve().is_relative_to(REPO), "private index belongs outside the repository")
            private_index.parent.mkdir(parents=True,exist_ok=True)
            write_json(private_index,{sha:sorted(paths) for sha,paths in sorted(self.registry.items())})


def verify_public(root):
    """Verify the self-contained public release against its declared hashes and item IDs."""
    manifest = load(root/"manifest.json")
    for filename, key in (("answers.jsonl","answers_sha256"),("tool-calls.jsonl","tool_calls_sha256"),
                          ("host-intake-lock.json","host_intake_lock_sha256")):
        require(digest(root/filename)==manifest[key], f"checksum mismatch: {filename}")
    cells=defaultdict(list)
    index={r["item_id"]:r for r in map(json.loads,(REPO/"data/indices/items.jsonl").read_bytes().splitlines())}
    case_items=defaultdict(list)
    for item in index.values():
        case_items[item["case_id"]].append(item)
    positions={item["item_id"]:pos for group in case_items.values()
               for pos,item in enumerate(sorted(group,key=lambda x:x["question_no"]),1)}
    rows=list(map(json.loads,(root/"answers.jsonl").read_bytes().splitlines()))
    require(len(rows)==manifest["rows"],"answer row count differs")
    for r in rows:
        item=index[r["question_id"]]
        require(item["case_id"]==r["case_id"] and positions[r["question_id"]]==r["position"],"item or position mismatch")
        cells[tuple(r[k] for k in ("suite","model","effort","condition","host","phase","case_id"))].append(r)
    seen=set()
    for key,group in cells.items():
        group.sort(key=lambda r:r["position"])
        require([r["position"] for r in group]==[1,2,3,4,5],"missing or duplicate item position")
        ref=group[0]["public_final"]
        require(all(r["public_final"]==ref for r in group),"inconsistent final reference")
        if ref:
            sha=ref["sha256"]
            path=root/"finals"/(sha+".json")
            require(re.fullmatch("[0-9a-f]{64}",sha) and sha==digest(path),"final hash differs")
            require(ref["kind"]!="whole_file" or sha==ref["container_sha256"],"whole file was modified")
            opts=choices_only(json.loads(path.read_bytes(),object_pairs_hook=no_dupes),[r["question_id"] for r in group])
            require(opts==[r["choice"] if r["status"]=="answered" else "X" for r in group],"public final choices differ")
            seen.add(sha)
        else:
            require(all(r["status"] not in ("answered","abstain") for r in group),"answered item lacks its final")
    require(seen=={p.stem for p in (root/"finals").glob("*.json")} and
            len(seen)==manifest["distinct_public_blobs"],"unreferenced or missing final file")
    keys=set()
    for call in map(json.loads,(root/"tool-calls.jsonl").read_bytes().splitlines()):
        case_key=tuple(call[k] for k in ("suite","model","effort","condition","host","phase","case_id"))
        key=case_key+(call["sequence"],)
        require(case_key in cells and key not in keys and call["tool"] in TOOL_NAMES,"tool call lacks a unique case/sequence")
        keys.add(key)
    require(len(keys)==manifest["tool_calls"],"tool row count differs")
    print(f"{len(rows)} item rows, {len(seen)} distinct final texts, {len(keys)} tool calls verified")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study",type=Path,help="private benchmark study directory")
    parser.add_argument("--local",type=Path,help="private benchmark build directory")
    parser.add_argument("--receipts",type=Path,help="archived champion-study provider outputs directory")
    parser.add_argument("--verify-public",action="store_true",help="verify the public files without a private archive")
    parser.add_argument("--out",type=Path,default=REPO/"data/raw/model-runs")
    parser.add_argument("--private-index",type=Path,help="optional SHA-to-local-path map outside the repository")
    parser.add_argument("--host-lock",type=Path,default=REPO/"data/raw/model-runs/host-intake-lock.json")
    args=parser.parse_args()
    if args.verify_public:
        verify_public(args.out)
        return
    if not all((args.study,args.local,args.receipts)):
        parser.error("export requires --study, --local, and --receipts")
    export=Export(args)
    export.champion()
    export.hong_kong()
    export.step(args.host_lock)
    export.save(args.host_lock,args.private_index)


if __name__=="__main__":
    main()

