"""Require dated identity and actual athletics starts in two independent archives."""
from build_athletics import (CACHE, FFA_URL, GLOBAL, HERE, MONTHS, en_date, fetch, norm, read_og_details, town)
from collections import Counter, defaultdict
from datetime import date
from bs4 import BeautifulSoup
import hashlib
import json
import re
from select_academie import digest,save_lines,load_lines

def first_results(soup):
    by_year=defaultdict(list); questionable=set()
    for table in soup.select("table.table"):
        if [v.get_text(" ",strip=True) for v in table.select("thead th")][:4]!=["Games","Discipline (Sport) / Event","NOC / Team","Pos"]:continue
        edition=None
        for row in table.select("tbody tr"):
            cells=row.find_all("td",recursive=False)
            if len(cells)<5: continue
            if "active" in (row.get("class") or []):
                title=cells[0].get_text(" ",strip=True)
                year=re.fullmatch(r"(\d{4}) Summer Olympics",title)
                is_athletics=cells[1].select_one('a[href="/sports/ATH"]')
                is_france=cells[2].select_one('a[href="/countries/FRA"]')
                edition=(int(year[1]),cells[0].a["href"]) if year and is_athletics and is_france else None
                continue
            if not edition or "(Olympic)" not in cells[1].get_text(" ",strip=True): continue
            position=cells[3].get_text(" ",strip=True)
            abbr=cells[3].select_one("abbrev")
            if position.startswith("DNS") or (abbr and abbr.get("title")=="Did Not Start"):continue
            if not (re.match(r"^=?\d",position) or position.startswith("DNF") or (abbr and abbr.get("title","").lower()=="also competed")):
                questionable.add(edition[0]);continue
            evlink=cells[1].select_one('a[href^="/results/"]')
            if evlink: by_year[edition[0]].append((edition[1],evlink["href"],position))
    return by_year,questionable

def competition_dates(raw,year):
    text=" ".join(raw.split()).replace(" – "," - ").replace("—","-")
    parts=text.split(" - ")
    end=en_date(parts[-1])
    if not end or end.year!=year: return None
    if len(parts)==1:return (end,end)
    if len(parts)!=2:return None
    m=re.fullmatch(r"(\d{1,2})(?: ("+"|".join(MONTHS)+r"))?",parts[0])
    if not m:return None
    start=date(year,MONTHS.index(m[2])+1 if m[2] else end.month,int(m[1]))
    return (start,end) if start<=end else None

def completed(d,b):
    return d.year-b.year-((d.month,d.day)<(b.month,b.day))

def verify(args,details,pool):
    og,old,ffa=args; ident=old["athlete_id"]
    try: profile,path=fetch("/athletes/"+ident)
    except (OSError, ValueError): return "profile failure",None
    fields={r.th.get_text(" ",strip=True):r.td.get_text(" ",strip=True) for r in profile.select(".biodata tr") if r.th and r.td}
    born=en_date(fields.get("Born","")); died=en_date(fields.get("Died",""))
    if not born or not died or born.isoformat()!=og["DATE"][:10]:return "current birth/death evidence incomplete",None
    place=re.search(r" in (.+?)(,|$)",fields["Born"])
    if not place or town(place[1])!=town(og["PLACE"]):return "current birthplace mismatch",None
    if "France" not in fields.get("NOC","") or "Competed in Olympic Games" not in fields.get("Roles",""):return "identity fields",None
    both=[fields.get(k,"").split("•",1) for k in ("Used name","Full name")]
    if not any(len(n)==2 and norm(n[1])==norm(og["FNAME"]) and norm(og["GNAME"]) in {norm(n[0]),norm(n[0].split()[0])} for n in both if n[0]):return "current name mismatch",None
    if og["OGID"] in pool and died.isoformat().replace("-","")!=pool[og["OGID"]]["insee"]["date_deces"]:return "civil/olympedia death conflict",None
    marks,questionable=first_results(profile)
    if not marks:return "no dated French athletics start",None
    first=min(marks)
    if questionable and min(questionable)<first: return "earlier unresolved start",None
    if min(y for y,r in ffa)!=first:return "earliest year disagrees",None
    usable=[r for y,r in ffa if y==first and not re.search("forfait|sous réserve|incertain|ne particip|absent|remplaçant",r["content"],re.I)
            and re.search(r"\b\d+(?:è|e|er)\b|\b\d+ m \d+|\d+[’'\"]\d+|\babandon\b",r["content"],re.I)]
    if not usable:return "no independent performance in federation table",None
    games_path=marks[first][0][0]+"/sports/ATH"
    try: games,games_file=fetch(games_path)
    except (OSError,ValueError):return "discipline calendar unavailable",None
    timing=next((tr.td.get_text(" ",strip=True) for tr in games.select("tr") if tr.th and tr.td and tr.th.get_text(strip=True)=="Dates"),"")
    interval=competition_dates(timing,first)
    if not interval:return "discipline date interval unavailable",None
    if not born<interval[0]<=interval[1]<died: return "invalid life interval",None
    lower,upper=(completed(d,born) for d in interval)
    if lower!=upper:return "birthday falls in competition interval",None
    trust,sex,_=details.get(og["OGID"],(None,None,None))
    if trust not in ("1","2","3","4","5"):return "OGD source grade",None
    refs=[dict(pdf_page=r["page"],locator=r["line"],line_sha256=hashlib.sha256(r["content"].encode()).hexdigest()) for r in usable]
    record=dict(ogid=og["OGID"],birth_source=og,source_grade=int(trust),source_sex=sex,
          event_type="first_olympic_athletics_start_for_france",event_year=first,event_date=None,event_date_precision="edition year; participation bounded by athletics competition days",
          event_date_lower=interval[0].isoformat(),event_date_upper=interval[1].isoformat(),event_age=lower,
          age_rule="Completed years are equal on both boundaries of the athletics competition; individual race day unspecified.",
          death_date=died.isoformat(),evidence_url="https://www.olympedia.org/athletes/"+ident,official_federation_pdf=FFA_URL,
          federation_rows=refs,profile_sha256=digest(path),discipline_url="https://www.olympedia.org"+games_path,discipline_sha256=digest(games_file),
          result_links=["https://www.olympedia.org"+m[1] for m in marks[first]],olympedia_id=ident,
          birth_precision="OGD civil clock minute and municipality; dated birth, place and death checked against Olympedia.",
          question="此人首次代表法国在夏季奥运会田径正式比赛实际出赛时，按生日计算已满多少周岁？")
    if og["OGID"] in pool:record["insee"]=pool[og["OGID"]]["insee"]
    return "matched",record

def main():
    details=read_og_details(GLOBAL/"sources/ogdb-pg-dump.zip")
    pool={r["ogid"]:r for r in load_lines(GLOBAL/"candidates-private.jsonl")}
    prior=set(json.loads((GLOBAL/"excluded-prior.private.json").read_bytes()))
    reasons=Counter(); rows=[]
    for arg in json.loads((HERE/"athletics-candidates.private.json").read_bytes()):
        status,r=verify(arg,details,pool);reasons[status]+=1
        if r and r["ogid"] not in prior:rows.append(r)
    ids=Counter(x["ogid"] for x in rows);sources=Counter(x["olympedia_id"] for x in rows)
    unique=[x for x in rows if ids[x["ogid"]]==1 and sources[x["olympedia_id"]]==1]
    save_lines(HERE/"athletics-first-games.private.jsonl",sorted(unique,key=lambda x:x["ogid"]))
    print("Athletics",len(unique),reasons,flush=True)
if __name__=="__main__":
    main()
