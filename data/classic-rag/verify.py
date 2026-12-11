"""Verify the fixed C006 search offline, using Python's SQLite FTS5."""
import argparse
import collections
import csv
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import unicodedata
import zipfile

HERE = Path(__file__).resolve().parent


def require(condition, error):
    if not condition:
        raise ValueError(error)


def digest(value):
    return hashlib.sha256(value if isinstance(value,bytes) else value.encode("utf8")).hexdigest()


def verify_rank(rows,record):
    grams=record["bigrams"]
    query=' OR '.join('"'+word+'"' for word in grams)
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE VIRTUAL TABLE s USING fts5(terms,tokenize='unicode61')")
        for row in rows:
            words=[word for word in grams for _ in range(int(row[word]))]
            length=int(row["indexed_tokens"])
            require(len(words)<=length,"词频超过段长")
            # BM25 for this OR query uses the four term frequencies, document
            # length, mean length and collection document frequencies only.
            words.extend(["pad"]*(length-len(words)))
            db.execute("INSERT INTO s(rowid, terms) VALUES(?,?)",(int(row["passage_id"])," ".join(words)))
        ranked=db.execute("SELECT rowid,bm25(s) FROM s WHERE s MATCH ? ORDER BY bm25(s),rowid LIMIT 4",(query,)).fetchall()
    require(len(ranked)==len(record["results"])==4,"命中数不同")
    for rank,((pid,score),stored) in enumerate(zip(ranked,record["results"],strict=True),1):
        require(pid==stored["passage"] and stored["rank"]==rank and math.isclose(score,stored["bm25"],abs_tol=1e-11,rel_tol=0),
                f"第 {rank} 名的段号或 BM25 分数不同")
    return ranked


def reproduce_hits(text,record,show):
    normalized=unicodedata.normalize("NFKC",text.replace("\r\n","\n"))
    tool_hits=[]
    for hit in record["results"]:
        pieces=[hit["passage_prefix"]]
        for part in hit["copy_from_nfkc_lf_transcription"]:
            if "copy" in part:
                start,end=part["copy"]
                pieces.append(normalized[start:end])
            else:
                pieces.append(part["literal"])
        raw="".join(pieces)
        require(len(raw)==hit["passage_length"] and digest(raw)==hit["passage_sha256"],"原段指纹不同")
        start,end=hit["excerpt_range"]
        excerpt=raw[start:end]
        require(digest(excerpt)==hit["excerpt_sha256"],"传回摘录不同")
        tool_hits.append(dict(book=hit["book"],section=hit["section"],passage=hit["passage"],offset=start,text=excerpt))
        if show:
            print(f"\n#{hit['rank']} · {hit['passage']} · [{start}, {end})\n{excerpt}")
    obj=dict(ok=True,query=record["query"],results=tool_hits)
    # The original function output is compact UTF-8 JSON. Check both common
    # serializer layouts against the hash retained from the actual request.
    encodings=[json.dumps(obj,ensure_ascii=False,separators=(",",":")),json.dumps(obj,ensure_ascii=False)]
    require(any(digest(serial)==record["tool_output_json_utf8_sha256"] for serial in encodings),"原生请求中的工具输出不同")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    supplied=parser.add_mutually_exclusive_group()
    supplied.add_argument("--transcription",type=Path,help="核对书源表中的小三爷整理本 TXT")
    supplied.add_argument("--pdf",type=Path,help="核对相同 PDF，需已安装 PyMuPDF")
    parser.add_argument("--show-excerpts",action="store_true",help="在本机显示四段实际模型输入")
    args=parser.parse_args()
    record=json.loads((HERE/"c006-query.json").read_bytes())
    sources=json.loads((HERE/"sources.json").read_bytes())
    with (HERE/"c006-ranking-input.csv").open(encoding="utf8",newline="") as f:
        rows=list(csv.DictReader(f))
    counts=collections.Counter(r["title"] for r in rows)
    require(len(rows)==len({r["passage_id"] for r in rows})==1036,"段号数量不同")
    with zipfile.ZipFile(HERE/"wikisource-texts.zip") as archived:
        require(len(archived.namelist())==9,"维基文库转录份数不同")
        for source in sources["texts"]:
            require(counts[source["title"]]==source["indexed_passages"],"索引各书段数不同")
            if "file_in_zip" in source:
                require(digest(archived.read(source["file_in_zip"]))==source["file_sha256"],"文本指纹不同")
    by_id={int(r["passage_id"]):r for r in rows}
    for hit in record["results"]:
        row=by_id[hit["passage"]]
        require(row["text_sha256"]==hit["passage_sha256"] and int(row["text_chars"])==hit["passage_length"]
                and row["title"]==hit["book"] and (row["section"] or None)==hit["section"]
                and int(row["seq"])==hit["seq"],"收件与索引的原段登记不同")
    ranked=verify_rank(rows,record)
    print("9 份公开 TXT、10 份建库输入的 1,036 个段号及查询排名核对一致。")
    for rank,(pid,score) in enumerate(ranked,1):
        print(f"{rank:2d}  {pid}  {score:.12f}")
    source=next(r for r in sources["texts"] if "local_pdf" in r)
    if args.transcription or args.pdf:
        if args.transcription:
            raw=args.transcription.read_bytes()
            require(digest(raw)==source["file_sha256"],"所选 TXT 与原件指纹不同")
            text=raw.decode("utf8")
        else:
            import fitz
            require(digest(args.pdf.read_bytes())==source["local_pdf"]["sha256"],"所选 PDF 与原件指纹不同")
            with fitz.open(args.pdf) as doc:
                text="\n".join(page.get_text() for page in doc)
            require(digest(text.replace("\n","\r\n"))==source["file_sha256"],"提取文字与原件不同")
        reproduce_hits(text,record,args.show_excerpts)
        print("四份完整命中段、四份实际摘录和原生请求中的工具输出均相同。")
    elif args.show_excerpts:
        parser.error("--show-excerpts 需同时提供 --transcription 或 --pdf")


if __name__=="__main__":
    main()
