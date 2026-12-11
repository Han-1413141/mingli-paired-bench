from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from mingli_paired.maya_calendar import (
    ANCHOR, DAY_NAMES, civil_day_chart, put_chart, read_json, validate_conversions,
)


def test_published_dates_and_boundary():
    reg = read_json(Path(__file__).resolve().parents[1] / "data/protocols/maya-calendar.json")
    validate_conversions(reg)
    # Adjacent ritual designations attested in the Guatemalan publication.
    assert civil_day_chart(date(1939, 11, 27))["day_name_kiche"] == "E"
    assert civil_day_chart(date(1940, 11, 26))["day_name_kiche"] == "No’j"


def test_complete_cycle():
    assert len({y for y,k in DAY_NAMES}) == len({k for y,k in DAY_NAMES}) == 20
    rows = [civil_day_chart(ANCHOR + timedelta(days=i)) for i in range(260)]
    assert len({(row["coefficient"], row["day_name_kiche"]) for row in rows}) == 260
    assert civil_day_chart(ANCHOR - timedelta(days=260)) == rows[0]


def test_chart_only_substitution():
    base = {"case_id": "C123", "chart": None, "birth_calendar_year": 2000, "questions": []}
    filled = put_chart(base, date(2000,1,1))
    assert filled["chart"]["coefficient"] == 11
    assert {k:v for k,v in filled.items() if k != "chart"} == {k:v for k,v in base.items() if k != "chart"}
    assert base["chart"] is None
    with pytest.raises(ValueError):
        put_chart(filled, date(2000,1,1))
    with pytest.raises(ValueError):
        put_chart(base, date(1999,1,1))
    with pytest.raises(TypeError):
        civil_day_chart(datetime(2000,1,1,23,59))
def test_hkg_binding_ignores_unrelated_methods_but_checks_all_used_fields(tmp_path):
    from mingli_paired.maya_calendar import collect_hong_kong, encoded, sha
    root = tmp_path
    packet_dir = root / "forms/no_chart/packets"
    packet_dir.mkdir(parents=True)
    (root / "private").mkdir()
    cid = "C999"
    packet = {"case_id":cid,"birth_calendar_year":2000,"questions":[{"item_id":"Q999","question":"Example","options":{"A":"one","B":"two"}}],"chart":None}
    original = encoded(packet)
    file = packet_dir / f"{cid}.json"
    file.write_bytes(original)
    handoff = {"case_ids":[cid],"cases":{cid:{"packet_file_sha256":{"no_chart":sha(original)}}},
               "chart_methods":{"western":"updated"}}
    (root/"handoff.json").write_bytes(encoded(handoff))
    observed = {cid:{"birth":{"year":2000,"month":1,"day":1}}}
    (root/"private/source-audit.json").write_bytes(encoded(observed))
    reg = {"hong_kong_items":{cid:["Q999"]},
           "hong_kong_material_sha256":sha(encoded({cid:{"template":packet,"civil_date":"2000-01-01"}}))}
    assert collect_hong_kong(root,reg)[cid]["chart"]["coefficient"] == 11
    observed[cid]["birth"]["day"] = 2
    (root/"private/source-audit.json").write_bytes(encoded(observed))
    with pytest.raises(ValueError, match="common fields or local dates changed"):
        collect_hong_kong(root,reg)
    observed[cid]["birth"]["day"] = 1
    (root/"private/source-audit.json").write_bytes(encoded(observed))
    packet["questions"][0]["question"] += " changed"
    file.write_bytes(encoded(packet))
    handoff["cases"][cid]["packet_file_sha256"]["no_chart"] = sha(file.read_bytes())
    (root/"handoff.json").write_bytes(encoded(handoff))
    with pytest.raises(ValueError, match="common fields or local dates changed"):
        collect_hong_kong(root,reg)
