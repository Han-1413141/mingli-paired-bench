import copy
import json
from pathlib import Path
import shutil

import pytest

from mingli_paired.views import read_json
from mingli_paired.year_response import (
    extract_reference, organizer_digest, outside_project, prepare, score, score_response,
)

PROJECT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(("raw", "expected"), [
    ("1988", "correct"), (" \t１９８８\r\n", "correct"), ("1９8８", "correct"),
    ("1989", "incorrect"), ("拒答\n", "abstained"),
    ("1988年", "invalid"), ("答案是1988", "invalid"), ("1987、1988", "invalid"),
    ("1987\n1988", "invalid"), ("1988\n拒答", "invalid"),
    ('{"year":1988}', "invalid"), (["1988"], "invalid"), (1988, "invalid"),
    ("١٩٨٨", "invalid"), ("¹⁹⁸⁸", "invalid"), ("\u200b1988", "invalid"),
    ("0988", "invalid"), (None, "invalid"), ("", "invalid"),
])
def test_frozen_response_grammar(raw, expected):
    assert score_response(raw, ["1988"]) == expected


def test_extract_acceptance_set():
    item = dict(answer_source="official", depends_on_item_ids=[], source_issues=[],
                options={"A": "1988年", "B": "１９８８", "C": "1999年", "D": "1990及1991"})
    key = dict(answer_source="official", accepted_answers=["A", "B"])
    years, evidence = extract_reference(item, key)
    assert years == ["1988"] and len(evidence) == 2
    for labels in (["A", "C"], ["D"], []):
        with pytest.raises(ValueError):
            extract_reference(item, {**key, "accepted_answers": labels})


def test_preregistered_set():
    protocol = read_json(PROJECT/"data/protocols/year-response.json")
    index = {r["item_id"]:r for r in map(json.loads,(PROJECT/"data/indices/items.jsonl").read_text(encoding="utf-8").splitlines())}
    rows = protocol["items"]
    assert len(rows) == len({r["item_id"] for r in rows}) == 11
    assert len({r["case_id"] for r in rows}) == 8
    assert sum(r["champion100"] for r in rows) == 7
    assert all(all(index[r["item_id"]][k] == v for k,v in r.items()) for r in rows)
    assert protocol["verified_uniform_windows"] == [] and protocol["blind_guess_distribution"] is None
    assert not set(protocol["candidate_ids_pending_primary_evidence"]) & {r["item_id"] for r in rows}


def test_local_packets_and_scoring(tmp_path):
    root = tmp_path/"source"
    root.mkdir()
    shutil.copytree(PROJECT/"examples/synthetic/charts", root/"charts")
    item = dict(item_id="Q001", case_id="C901", source_coordinate="2200-Q01", year=2200,
                champion100=False, question="虚构事件发生在哪一年？", options={"A":"1988","B":"1989"},
                answer_source="official", depends_on_item_ids=[], source_issues=[])
    key = dict(item_id="Q001", accepted_answers=["A"], answer_source="official")
    case = dict(case_id="C901", profile={"birth":{"year":1900,"month":1,"day":1},"private":"omit"})
    for name, row in (("items", item), ("keys", key), ("cases", case)):
        (root/f"{name}.jsonl").write_text(json.dumps(row)+"\n",encoding="utf-8")
    (root/"summary.json").write_text(json.dumps({"source_commit":"fake"}),encoding="utf-8")
    entry = {k:item[k] for k in ("item_id","case_id","source_coordinate","champion100")}
    registration = {"schema":"mingli-open-year/1","source_commit":"fake","tracks":["bazi","ziwei"],
                    "source_evidence":{"2200":{}},"items":[entry],"revision":"test",
                    "organizer_inputs_sha256":organizer_digest([item],[key],[case])}
    reg_path = tmp_path/"reg.json"
    reg_path.write_text(json.dumps(registration),encoding="utf-8")
    out = tmp_path/"packets"
    judge = prepare(root,out,reg_path)
    common = {}
    for track in registration["tracks"]:
        packet = read_json(out/track/"Q001.json")
        assert set(packet) == {"instructions","question","birth_calendar_year","contest_year","track","chart"}
        assert set(packet["chart"]) == ({"四柱","大运"} if track == "bazi" else {"五行局","十二宫"})
        assert "1988" not in json.dumps(packet["question"])
        common[track] = {k:v for k,v in packet.items() if k not in ("track","chart")}
    assert common["bazi"] == common["ziwei"]
    form = judge["forms"]["bazi"]["form_id"]
    row = {"form_id":form, "item_id":"Q001","response":"1988"}
    assert score(judge,"bazi",[row])["score"] == 1
    assert score(judge,"bazi",[])["counts"]["missing"] == 1
    for rejected in ([row, row],[{**row,"item_id":"Q002"}],[{**row,"other":1}]):
        with pytest.raises(ValueError):
            score(judge,"bazi",rejected)
    with pytest.raises(ValueError):
        score(judge,"ziwei",[row])
    with pytest.raises(FileExistsError):
        prepare(root,out,reg_path)
    changed = copy.deepcopy(key)
    changed["accepted_answers"] = ["B"]
    (root/"keys.jsonl").write_text(json.dumps(changed)+"\n",encoding="utf-8")
    with pytest.raises(ValueError, match="Frozen source"):
        prepare(root,tmp_path/"tampered",reg_path)
    with pytest.raises(ValueError, match="outside"):
        outside_project(PROJECT/"data"/"packets")
