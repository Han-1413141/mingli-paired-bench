"""Rebuild the Ziwei school's two video-answer rounds without shipping third-party prompts or keys."""
import argparse
import json
from pathlib import Path
import re

from build_ziweicn import ABC, LOCK as HTML_LOCK, duplicate_report, dump, fetch, read_body, sha

LOCK = Path(__file__).resolve().parents[1] / "data/sources/ziweicn-lectures.json"


def parse_round(round_, lines):
    rows=[]
    cursor=0
    numbers=round_["source_question_numbers"]
    for i,(no,count) in enumerate(zip(numbers, round_["option_counts"], strict=True)):
        regex=rf"^{no}\s*[.、]\s*(.+)$"
        first=next(j for j in range(cursor,len(lines)) if re.match(regex,lines[j]))
        question=re.match(regex,lines[first])[1].rstrip("*").strip()
        options=lines[first+1:first+1+count]
        if len(options)!=count or len(set(options))!=count or any(re.match(r"^\d+[.、]",x) for x in options):
            raise ValueError("Question options changed")
        rows.append(dict(case_id=round_["case_id"],item_id=f"{round_['case_id']}-Q{no:02}",question_no=no,
                         year=2022,question=question,options=dict(zip(ABC,options)),weight=1,
                         weight_basis="one_correct_response",response_format="single_select",
                         score_eligible=True,answer_source="organizer_video"))
        cursor=first+1+count
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ["cache","out"]:
        parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--fetch",action="store_true",help="Fetch missing official pages, charts and videos")
    parser.add_argument("--transcription",type=Path,help="Locally transcribed option letters for the pinned videos")
    parser.add_argument("--second-transcription",type=Path,help="Compare an independently prepared local review against the first")
    parser.add_argument("--core",type=Path,help="Optional local main benchmark for overlap checks")
    parser.add_argument("--readings",type=Path,help="Optional local visible natal-chart and birth-date readings")
    args=parser.parse_args()
    lock=json.loads(LOCK.read_text(encoding="utf-8"))
    html=json.loads(HTML_LOCK.read_text(encoding="utf-8"))["pages"]
    args.out.mkdir(parents=True,exist_ok=True)
    args.cache.mkdir(parents=True,exist_ok=True)
    for name,spec in lock["images"].items():
        if sha(fetch(args.cache/name,spec,args.fetch))!=spec["sha256"]:
            raise ValueError(f"Chart image changed: {name}")
    if args.transcription:
        supplied=json.loads(args.transcription.read_text(encoding="utf-8"))
        if set(supplied)!={r["case_id"] for r in lock["rounds"]}:
            raise ValueError("Transcription case IDs differ from the source lock")
    else:
        supplied=None
    if args.second_transcription:
        if not supplied or args.second_transcription.resolve()==args.transcription.resolve():
            raise ValueError("Use two independently prepared local transcriptions")
        if json.loads(args.second_transcription.read_text(encoding="utf-8"))!=supplied:
            raise ValueError("Transcriptions disagree. Review the official video windows before scoring.")
    cases,items,keys,template=[],[],[],{}
    for r in lock["rounds"]:
        case=r["case_id"]
        vid=r["video"]
        if sha(fetch(args.cache/vid["cache_filename"],vid,args.fetch))!=vid["sha256"]:
            raise ValueError(f"Lecture video changed: {case}")
        p=r["question_page"]
        lines=read_body(args.cache/(p+".html"),html[p],args.fetch)
        # Verify the organizer's result page even when the recording is linked separately.
        answer_page=r["organizer_answer_page"]
        if answer_page!=p:
            read_body(args.cache/(answer_page+".html"),html[answer_page],args.fetch)
        loaded=parse_round(r,lines)
        cases.append(dict(case_id=case,year=2022,chart_assets=r["charts"],source_url=html[p]["url"]))
        template[case]={str(i["question_no"]):"" for i in loaded}
        if supplied and set(supplied[case])!=set(template[case]):
            raise ValueError(f"Transcription question numbers differ for {case}")
        for row,seconds in zip(loaded,r["answer_windows_seconds"],strict=True):
            row["source_url"]=html[p]["url"]
            items.append(row)
            if supplied:
                answer=supplied[case][str(row["question_no"])]
                if answer not in row["options"]:
                    raise ValueError(f"Missing or invalid transcription at {row['item_id']}")
                keys.append(dict(case_id=case,item_id=row["item_id"],answer=answer,accepted_answers=[answer],
                                 local_transcriptions_compared=2 if args.second_transcription else 1,
                                 source_url=vid["url"],answer_window_seconds=seconds))
    if args.core:
        readings=json.loads(args.readings.read_text(encoding="utf-8")) if args.readings else []
        qy=read_body(args.cache/"qy1.html",html["qy1"],args.fetch)
        report=duplicate_report(lock["rounds"],items,args.core,readings,qy)
        (args.out/"duplicates.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    dump(args.out/"cases.jsonl",cases)
    dump(args.out/"items.jsonl",items)
    if supplied:
        dump(args.out/"keys.jsonl",keys)
    elif (args.out/"keys.jsonl").exists():
        raise ValueError("Output already contains keys. Use a fresh review directory or supply --transcription.")
    (args.out/"transcription-template.json").write_text(json.dumps(template,indent=2)+"\n",encoding="utf-8")
    print(f"Verified {len(cases)} source cases, {len(items)} questions and {len(keys)} locally supplied video keys.")


if __name__=="__main__":
    main()
