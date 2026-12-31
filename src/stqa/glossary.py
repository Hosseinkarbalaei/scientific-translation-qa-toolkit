"""Versioned, editable EN/FA terminology candidates for technical engineering QA.

A term-bank match is lexical evidence, not semantic translation validation.
The source and target inventories are independent; no sentence alignment.
"""
from __future__ import annotations
import csv
import json
import re
import unicodedata
from importlib.resources import files
from pathlib import Path
from typing import Iterable

GLOSSARY_VERSION="0.2.0"
FILES=("semiconductor.json","circuits_signals.json","control_power.json")
FIELDS=("id","domain","term_en","aliases_en","preferred_fa","alternatives_fa","definition_en","notes_fa","context_en")
LIST_FIELDS={"aliases_en","preferred_fa","alternatives_fa"}
DOMAINS={"semiconductor","fabrication","circuits","signals","communications","control","power","electromagnetics","measurement"}
ID_RE=re.compile(r"^[a-z][a-z0-9-]{1,100}$")
_ARABIC_RE=re.compile(r"[\u0600-\u06ff]")
# Explicitly normalize variants, never modify original document or stored term.
def normalize_fa(value:str)->str:
    value=unicodedata.normalize("NFKC",value).translate(str.maketrans({"ي":"ی","ى":"ی","ك":"ک","ۀ":"ه","ة":"ه","\u200c":" ","\u200d":" ","\u200e":"","\u200f":"","\u0640":""}))
    value="".join(c for c in value if not unicodedata.combining(c))
    value=re.sub(r"[\u2066-\u2069]","",value)
    return " ".join(value.split()).casefold()

def normalize_en(value:str)->str:
    value=unicodedata.normalize("NFKC",value).replace("–","-").replace("—","-").replace("−","-")
    return " ".join(value.split())

def validate_entries(entries:list[dict])->list[dict]:
    if not isinstance(entries,list) or not entries:raise ValueError("Glossary must be a non-empty array of records.")
    ids=set()
    for e in entries:
        if not isinstance(e,dict) or set(e)!=set(FIELDS):raise ValueError("Glossary records must contain exactly the documented fields.")
        if not isinstance(e["id"],str) or not ID_RE.fullmatch(e["id"]) or e["id"] in ids:raise ValueError("Glossary IDs must be safe and unique.")
        ids.add(e["id"])
        if e["domain"] not in DOMAINS:raise ValueError(f"Unknown glossary domain: {e['domain']!r}")
        for f in FIELDS:
            v=e[f]
            if f in LIST_FIELDS:
                if not isinstance(v,list) or any(not isinstance(s,str) or not s.strip() for s in v):raise ValueError(f"{e['id']}: {f} must be an array of non-empty strings.")
                if len(v)!=len(set(v)):raise ValueError(f"{e['id']}: duplicate {f} values.")
            elif not isinstance(v,str) or not v.strip():raise ValueError(f"{e['id']}: {f} must not be empty.")
        if not e["preferred_fa"] or any(not _ARABIC_RE.search(v) for v in e["preferred_fa"]):raise ValueError(f"{e['id']}: preferred_fa requires Persian text.")
    return sorted(entries,key=lambda e:(e["domain"],e["term_en"].casefold(),e["id"]))

def load_glossary(custom:Path|str|None=None)->list[dict]:
    if custom:
        p=Path(custom)
        if p.stat().st_size>10*1024*1024:raise ValueError("Glossary exceeds 10 MiB safety limit.")
        if p.suffix.lower()==".csv":
            with p.open(encoding="utf-8-sig",newline="") as f:
                data=list(csv.DictReader(f))
            for e in data:
                for k in LIST_FIELDS:
                    try:e[k]=json.loads(e[k])
                    except (KeyError,json.JSONDecodeError,TypeError) as err:raise ValueError(f"CSV field {k} must be a JSON array.") from err
        else:
            data=json.loads(p.read_text(encoding="utf-8-sig"))
            if isinstance(data,dict):data=data.get("entries")
        return validate_entries(data)
    root=files("stqa").joinpath("data")
    data=[]
    for name in FILES:data.extend(json.loads(root.joinpath(name).read_text(encoding="utf-8")))
    return validate_entries(data)

def glossary_search(entries:list[dict],query:str,domains:Iterable[str]|None=None,limit:int=50)->list[dict]:
    if limit<1 or limit>1000:raise ValueError("Limit must be between 1 and 1000.")
    domain_set=set(domains or ())
    if not domain_set<=DOMAINS:raise ValueError("Unknown glossary domain.")
    q=normalize_fa(query)
    if not q:raise ValueError("Search query must not be blank.")
    def score(e):
        terms=[e["term_en"],*e["aliases_en"],*e["preferred_fa"],*e["alternatives_fa"]]
        ts=[normalize_fa(x) for x in terms]
        if q in ts:return 0
        if any(x.startswith(q) for x in ts):return 1
        if any(q in x for x in ts):return 2
        if q in normalize_fa(e["context_en"]+" "+e["definition_en"]+" "+e["notes_fa"]):return 3
        return 4
    rows=[e for e in entries if not domain_set or e["domain"] in domain_set]
    return sorted((e for e in rows if score(e)<4),key=lambda e:(score(e),e["domain"],e["term_en"].casefold(),e["id"]))[:limit]

def export_glossary(entries:list[dict],fmt:str)->str:
    if fmt=="json":return json.dumps({"glossary_version":GLOSSARY_VERSION,"entries":entries},ensure_ascii=False,indent=2)+"\n"
    if fmt!="csv":raise ValueError("Format must be json or csv.")
    from io import StringIO
    s=StringIO(newline="")
    w=csv.DictWriter(s,fieldnames=FIELDS);w.writeheader()
    for e in entries:w.writerow({k:json.dumps(v,ensure_ascii=False) if k in LIST_FIELDS else v for k,v in e.items()})
    return s.getvalue()

def _hits_en(blocks:list[str],terms:list[str])->list[dict]:
    hits=[]
    for term in dict.fromkeys(terms):
        t=normalize_en(term)
        # Short uppercase engineering abbreviations must not match ordinary lowercase words.
        flags=0 if re.fullmatch(r"[A-Z][A-Z0-9-]{0,5}",t) else re.IGNORECASE
        pattern=re.compile(r"(?<![\w])"+re.escape(t)+r"(?![\w])",flags)
        for idx,block in enumerate(blocks):
            count=len(pattern.findall(block))
            if count:hits.append({"block":idx,"term":term,"count":count})
    return hits

def _hits_fa(blocks:list[str],terms:list[str])->list[dict]:
    hits=[]
    for term in dict.fromkeys(terms):
        t=normalize_fa(term)
        pattern=re.compile(r"(?<!\w)"+re.escape(t)+r"(?!\w)")
        for idx,block in enumerate(blocks):
            count=len(pattern.findall(block))
            if count:hits.append({"block":idx,"term":term,"count":count})
    return hits

def glossary_check(source_blocks:list[str],target_blocks:list[str],entries:list[dict],domains:Iterable[str]|None=None)->dict:
    domain_set=set(domains or ())
    if not domain_set<=DOMAINS:raise ValueError("Unknown glossary domain.")
    left=[normalize_en(x) for x in source_blocks];right=[normalize_fa(x) for x in target_blocks]
    records=[]
    for e in entries:
        if domain_set and e["domain"] not in domain_set:continue
        source=_hits_en(left,[e["term_en"],*e["aliases_en"]])
        if not source:continue
        preferred=_hits_fa(right,e["preferred_fa"])
        alternatives=_hits_fa(right,e["alternatives_fa"])
        records.append({**e,"source_evidence":source,"preferred_evidence":preferred,"alternative_evidence":alternatives,
            "status":"preferred_candidate_seen" if preferred else "alternative_candidate_seen" if alternatives else "no_listed_candidate_seen"})
    # Shared English lexical keys between matching records are ambiguity candidates, not errors.
    signatures={}
    for e in records:
        for x in e["source_evidence"]:
            key=normalize_en(x["term"]).casefold()
            signatures.setdefault(key,set()).add(e["id"])
    for e in records:
        peers={id for x in e["source_evidence"] for id in signatures[normalize_en(x["term"]).casefold()] if id!=e["id"]}
        e["context_candidates"]=sorted(peers)
        e["context_ambiguous"]=bool(peers)
    return {"glossary_version":GLOSSARY_VERSION,"mode":"document_wide_lexical_advisory","entry_count":len(entries),
        "domains_filter":sorted(domain_set),"summary":{"matched_entries":len(records),
        "preferred_seen":sum(x["status"]=="preferred_candidate_seen" for x in records),
        "alternative_seen":sum(x["status"]=="alternative_candidate_seen" for x in records),
        "no_listed_candidate_seen":sum(x["status"]=="no_listed_candidate_seen" for x in records),
        "context_ambiguous":sum(x["context_ambiguous"] for x in records)},"advisories":records,
        "limitations":["A listed Persian term elsewhere in the document is not evidence of correct local translation.",
        "Missing listed terms may be correct paraphrases, inflections or domain-specific alternatives.",
        "Literal English matches can overlap or be ambiguous; review context and source/target passages rather than replacing terms automatically.",
        "The seed glossary is an original editorial starting point, not an authoritative standard or exhaustive dictionary."]}
