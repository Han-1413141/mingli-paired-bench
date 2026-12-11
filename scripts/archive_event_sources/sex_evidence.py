"""Build a source-linked sex sidecar without altering event snapshots."""
import re
from bs4 import BeautifulSoup
from collections import Counter
from build_academie import SOURCE
from select_academie import HERE, CACHE,load_lines,save_lines,digest

def acad(row):
    url=row["evidence_url"]; path=CACHE / (url.rsplit("/",1)[-1]+".html")
    soup=BeautifulSoup(path.read_bytes(),"lxml")
    heading=soup.h1.get_text(" ",strip=True); birth=soup.select_one(".field-name-field-body").get_text(" ",strip=True)
    pronoun=re.match(r"^(Né|Née)\b",birth)
    election=re.search(r"\b(Élu|Élue) en \d{4} au fauteuil",heading)
    a={"Né":"M","Née":"F"}.get(pronoun[1] if pronoun else "")
    b={"Élu":"M","Élue":"F"}.get(election[1] if election else "")
    return (a if a and a==b else None,"Académie française birth and election grammatical forms",path)

def sport(row):
    path=SOURCE/"olympedia-cache"/("athletes_"+row["olympedia_id"]+".html")
    soup=BeautifulSoup(path.read_bytes(),"lxml")
    sex=next((tr.td.get_text(" ",strip=True) for tr in soup.select(".biodata tr") if tr.th and tr.td and tr.th.get_text(strip=True)=="Sex"),"")
    return ({"Male":"M","Female":"F"}.get(sex),"Olympedia biodata Sex field",path)

def run(name,func,outname):
    rows=[]
    for r in load_lines(HERE/name):
        secondary,kind,path=func(r)
        if digest(path)!=r["profile_sha256"]:raise ValueError(f"Profile fingerprint mismatch {path}")
        og=r.get("source_sex")
        reported=og if og in ("M","F") else secondary
        if og in ("M","F") and secondary and og!=secondary:reported=None;kind="conflicting evidence"
        elif og in ("M","F"):kind="OGD person.sex"+(" and "+kind if secondary else "")
        rows.append(dict(ogid=r["ogid"],sex=reported,evidence_kind=kind,profile_sha256=r["profile_sha256"],source_url=r["evidence_url"]))
    save_lines(HERE/outname,rows)
    print(outname,Counter(r['sex'] for r in rows),digest(HERE/outname))
if __name__=="__main__":
    run("academie-elections.private.jsonl",acad,"academie-sex.private.jsonl")
    run("athletics-first-games.private.jsonl",sport,"athletics-sex.private.jsonl")
