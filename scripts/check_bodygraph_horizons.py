"""Compare the production wheel against the frozen RoxyAPI/Horizons solar reference."""
import argparse
import csv
from datetime import datetime,timedelta,timezone
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from mingli_paired.bodygraph import chart

COMMIT = "c2d9c442b9e2057dc34867fb2fe0ae5b7a01ea43"
LOCK = {"charts.csv":"3486243081e9614154f79774bee5d9a1a70324486d9bbdb4c05bc63d3d9dff72",
        "references.json":"67f5bfe5e8ed751cd9495f407b502573d3d8dedc95394678137e51014c3e4045"}


def compare(directory):
    for name,sha in LOCK.items():
        if hashlib.sha256((directory/name).read_bytes()).hexdigest()!=sha:
            raise ValueError(f"Use unmodified {name} from {COMMIT}")
    with (directory/"charts.csv").open(encoding="utf-8",newline="") as source:
        inputs = {r["chart_id"]:r for r in csv.DictReader(source)}
    refs=json.loads((directory/"references.json").read_bytes())
    results=[]
    for case in refs["cases"]:
        input_row = case["input"] if "input" in case else inputs[case["chart"]]
        zone_text=str(input_row["timezone"])
        zone = ZoneInfo(zone_text) if "/" in zone_text else timezone(timedelta(hours=float(zone_text)))
        birth=datetime.fromisoformat(input_row["date"]+"T"+input_row["time"]).replace(tzinfo=zone)
        values, timing=chart(birth)
        expected=case["expected"]
        ref=datetime.fromisoformat(expected["design instant"])
        computed=datetime.fromisoformat(timing["设计UTC"]).replace(tzinfo=timezone.utc)
        difference=abs((ref-computed).total_seconds())
        fields={"profile":values["人生角色"]}
        for eng_side,side in (("personality","人格"),("design","设计")):
            for eng_body,body in (("Sun","太阳"),("Earth","地球")):
                gate,line=map(int,values[side][body].split("."))
                fields[f"{eng_side} {eng_body} gate"]=gate
                fields[f"{eng_side} {eng_body} line"]=line
        results.append({"case":case["id"],"design_delta_seconds":round(difference,3),
                        "design_within_60s":difference<=60,
                        "discrete_matches":sum(x==expected[k] for k,x in fields.items())})
    return {"source_commit":COMMIT,"cases":results}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--references",required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(compare(args.references),indent=2))
