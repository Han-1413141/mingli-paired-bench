"""Validate academy election dates against the official chair and member biography."""
from build_academie import BASE, CACHE, GLOBAL, HERE, city, norm, read_og_details
from collections import Counter
from datetime import datetime, date
from hashlib import sha256
from pathlib import Path
from bs4 import BeautifulSoup
import json
import re

MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
FDATE = r"\b(\d{1,2})(?:\s*er)?\s+(" + "|".join(MONTHS) + r")\s*(\d{4})\b"

def dates(text):
    return [(m, date(int(m[3]), MONTHS.index(m[2])+1, int(m[1]))) for m in re.finditer(FDATE,text,re.I)]

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def load_lines(path):
    return [json.loads(t) for t in path.read_text(encoding="utf-8-sig").splitlines() if t.strip()]

def save_lines(path, rows):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    tmp.replace(path)

def assess(entry, og, details):
    path=CACHE / (entry["path"].rsplit("/",1)[1]+".html")
    if not path.is_file(): return "profile unavailable",None
    soup=BeautifulSoup(path.read_bytes(),"lxml")
    b=soup.select_one(".field-name-field-body")
    if not b: return "biography unavailable",None
    text=" ".join(b.get_text(" ",strip=True).split())
    first=re.split(r"[.;]",text,maxsplit=1)[0]
    birthday=date.fromisoformat(og["DATE"][:10])
    elected=datetime.strptime(entry["event_date"],"%d-%m-%Y").date()
    if not re.match(r"Née?\s",first,re.I) or [d for _,d in dates(first)] != [birthday]:
        return "birth date uncorroborated",None
    loc=re.search(r"(?:\bà|\bau|\baux)\s+([^,(]+)",first,re.I)
    if not loc: return "birth municipality missing",None
    birthplace=re.split(r"\s+le\s+\d|\s+dans\s+|\s+en\s+\d",loc[1],maxsplit=1,flags=re.I)[0].strip()
    if city(birthplace)!=city(og["PLACE"]): return "birth municipality differs",None
    if not (re.search(r"\b(?:mort[e]?|décéd[ée]e?)\s+(?:(?:à|au|aux)\s+[^.]{1,40}?\s+)?le\s+" + FDATE, text,re.I)):
        return "explicit death date missing",None
    death_dates=[]
    for match in re.finditer(r"(?:^|[.!?]\s+|\b[iI]l est |\b[eE]lle est )(?:mort[e]?|décéd[ée]e?)\s+(?:(?:à|au|aux)\s+[^.]{1,40}?\s+)?le\s+" + FDATE, text,re.I):
        death_dates.append(dates(match[0])[0][1])
    if len(set(death_dates))!=1: return "ambiguous death date",None
    death=death_dates[0]
    if not birthday<elected<=death: return "date order",None
    if not re.search(r"[ÉE]lu(?:e)? en "+str(elected.year)+r" au fauteuil "+str(entry["seat"])+r"\b",soup.select_one("h1").get_text(" ",strip=True),re.I):
        return "roster/profile election conflict",None
    explicit=any(d==elected and re.search(r"\b(?:élu[e]?|élut|élurent|élection|é[lL]isait|élisait|élire|é[lL]isent)\b",text[max(0,m.start()-150):m.start()],re.I) for m,d in dates(text))
    if not explicit: return "election day and verb not corroborated in biography",None
    trust,sex,_=details.get(og["OGID"],(None,None,None))
    if trust not in ("1","2","3","4","5"): return "source grade",None
    return "matched",dict(ogid=og["OGID"],birth_source=og,source_grade=int(trust),source_sex=sex,
            event_type="election_academie_francaise",event_year=elected.year,event_age=elected.year-birthday.year-((elected.month,elected.day)<(birthday.month,birthday.day)),
            event_date=elected.isoformat(),event_date_precision="day",death_date=death.isoformat(),
            evidence_url=BASE+entry["path"],profile_sha256=digest(path),roster_url=entry["roster_url"],
            roster_sha256=digest(CACHE/f"seat-{entry['seat']}.html"),official_seat=entry["seat"],
            official_birth_municipality=birthplace,birth_precision="OGD local time recorded to minute and UT, municipality. Birth date and municipality checked against Academy biography. Clock time comes from OGD alone.",
            question="此人当选法兰西学术院院士当天，按生日计算已满多少周岁？")

def main():
    prior=set(json.loads((GLOBAL/"excluded-prior.private.json").read_bytes()))
    pairs=json.loads((HERE/"academie-candidates.private.json").read_bytes())
    dt=read_og_details(GLOBAL/"sources/ogdb-pg-dump.zip")
    rows=[]; reasons=Counter()
    for ent,og in pairs:
        status,r=assess(ent,og,dt); reasons[status]+=1
        if r and r["ogid"] not in prior: rows.append(r)
    ogids=Counter(x["ogid"] for x in rows); profiles=Counter(x["evidence_url"] for x in rows)
    unique=[x for x in rows if ogids[x["ogid"]]==1 and profiles[x["evidence_url"]]==1]
    save_lines(HERE/"academie-elections.private.jsonl",sorted(unique,key=lambda x:x["ogid"]))
    print("Academy",len(unique),reasons)
if __name__=="__main__": main()
