"""Join official French Athletics results to Olympedia identities and OGD birth records."""
from collections import defaultdict, Counter
from datetime import datetime,date
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv,json,re,unicodedata
import requests
from bs4 import BeautifulSoup
from build_academie import SOURCE,HERE,GLOBAL,ogdb_rows,read_og_details,city,norm
from select_academie import load_lines,save_lines,digest

FFA_URL="https://www.athle.fr/pdf/JO_historique.pdf"
FFA_LINES=SOURCE/"ffa-document-lines.private.jsonl"
BIOS_URL="https://raw.githubusercontent.com/KeithGalli/Olympics-Dataset/master/athletes/bios.csv"
BIOS=SOURCE/"bios.csv"
CACHE=SOURCE/"olympedia-cache"
CACHE.mkdir(exist_ok=True)
MONTHS="January February March April May June July August September October November December".split()
DATE_RE=r"(\d{1,2}) ("+"|".join(MONTHS)+r") (\d{4})"
def en_date(s):
    m=re.match(DATE_RE,s)
    if m:
        return date(int(m[3]),MONTHS.index(m[2])+1,int(m[1]))
    return None

def tokens(s):
    return re.findall("[a-z0-9]+",unicodedata.normalize("NFKD",s.lower().replace("œ","oe")).encode("ascii","ignore").decode())
def town(s):
    s=re.sub(r"^(Paris|Lyon|Marseille)\s+[XVI]+e?r?$",r"\1",s,flags=re.I)
    return city(s)
def fetch(path):
    html_path=CACHE/(path.strip("/").replace("/","_")+".html")
    if not html_path.is_file():
        response=requests.get("https://www.olympedia.org"+path,timeout=(6,18));response.raise_for_status()
        if b"Olympedia" not in response.content: raise ValueError("Unexpected content")
        html_path.write_bytes(response.content)
    return BeautifulSoup(html_path.read_bytes(),"lxml"),html_path

def ffa_index():
    rows=[]
    edition=None
    for r in load_lines(FFA_LINES):
        text=r["content"]
        heading=re.search(r"(1896|19\d\d|2000)\s*:\s*\w",text)
        if heading: edition=int(heading[1]);text=text[heading.end(1):]
        if edition and edition not in (1904,1906):
            rows.append((edition," "+" ".join(tokens(text))+" ",r))
    return rows

def shortlist():
    if not BIOS.exists():
        response=requests.get(BIOS_URL,timeout=60);response.raise_for_status();BIOS.write_bytes(response.content)
    lookup=defaultdict(list)
    for og in ogdb_rows(GLOBAL/"sources/ogdb-time.csv.zip"):
        if not all(og.get(k) for k in ("CY","PLACE","DATE","DATE-UT","GEOID","LG","LAT","GNAME","FNAME")) or og["CY"]!="FR":continue
        lookup[(og["DATE"][:10],town(og["PLACE"]),norm(og["FNAME"]))].append(og)
    ffa=ffa_index()
    matches=[]
    with BIOS.open(encoding="utf-8-sig",newline="") as f:
        for bio in csv.DictReader(f):
            if "France" not in bio["NOC"] or "Competed in Olympic Games" not in bio["Roles"]:continue
            born=en_date(bio["Born"]);death=en_date(bio["Died"])
            if not born or not death:continue
            place=re.search(r" in (.+?)(,| \()",bio["Born"])
            if not place or not bio["Born"].endswith("(FRA)"):continue
            names=[n.split("•",1) for n in (bio["Used name"],bio["Full name"]) if "•" in n]
            ogs={}
            for given,surname in names:
                for og in lookup[(born.isoformat(),town(place[1]),norm(surname))]:
                    if norm(og["GNAME"]) in (norm(given),norm(given.split()[0])):
                        ogs[og["OGID"]]=og
            if len(ogs)!=1:continue
            og=next(iter(ogs.values()))
            full_name=og["FNAME"]+" "+og["GNAME"]
            queries={" "+" ".join(tokens(full_name))+" "}
            queries.update(" "+" ".join(tokens(surname+" "+given))+" " for given,surname in names)
            found=[(year,r) for year,txt,r in ffa if any(q in txt for q in queries)]
            if found:
                matches.append((og,bio,found))
    return matches

def cached_matches(arg):
    og,bio,found=arg
    path="/athletes/"+bio["athlete_id"]; page,_=fetch(path)
    return (og,bio,found)

if __name__=="__main__":
    matches=shortlist();print("FFA+identity candidate count",len(matches),flush=True)
    (HERE/"athletics-candidates.private.json").write_text(json.dumps(matches,ensure_ascii=False),encoding="utf-8")
    errors=[]
    with ThreadPoolExecutor(3) as pool:
        for i,f in enumerate([pool.submit(cached_matches,m) for m in matches]):
            try: f.result()
            except (OSError,ValueError) as err: errors.append((matches[i][1]["athlete_id"],repr(err)))
    if errors:
        raise RuntimeError(f"Incomplete athlete profiles: {errors}")
