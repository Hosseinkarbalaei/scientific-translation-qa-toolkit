"""Assemble machine-readable evidence and a self-contained review dashboard."""
from __future__ import annotations
import html
import json
from pathlib import Path
from typing import Any

def _document_info(doc: dict) -> dict:
    # Store no file path, author metadata or full extracted paragraphs in the default report.
    return {k:doc[k] for k in ("format","audit","warnings","provenance") if k in doc} | {"block_count":len(doc.get("blocks",[]))}

def run_comparison(source: Path, target: Path, *, glossary_file=None, domains=None, include_glossary=True) -> dict:
    from .documents import read_pdf, read_docx
    from .compare import compare_documents
    from . import __version__
    if source.suffix.lower() not in (".pdf",".docx"):raise ValueError("Source must be a PDF or DOCX.")
    if target.suffix.lower()!=".docx":raise ValueError("Target must be a DOCX.")
    left,right=(read_docx(source) if source.suffix.lower()==".docx" else read_pdf(source)),read_docx(target)
    result=compare_documents(left["blocks"],right["blocks"])
    report={"schema_version":"1.1","tool_version":__version__,
        "disclaimer":"Evidence flags are heuristic; review the source and translation manually. Not a translation or scientific correctness certificate.",
        "source":_document_info(left),"target":_document_info(right),"comparison":result}
    if include_glossary:
        from .glossary import load_glossary,glossary_check
        report["glossary"]=glossary_check(left["blocks"],right["blocks"],load_glossary(glossary_file),domains)
    return report

def render_html(report:dict) -> str:
    payload=json.dumps(report,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Scientific Translation QA | review report</title>
<style>
:root{font-family:system-ui,-apple-system,sans-serif;color:#15223b;background:#f0f4f8}
body{margin:0}.wrap{max-width:1050px;margin:auto;padding:clamp(16px,4vw,44px)}
header{padding:26px 30px;background:linear-gradient(135deg,#102544,#254c69);border-radius:18px;color:#fff}
.eyebrow{font-size:12px;letter-spacing:2px;font-weight:700;color:#6ce0d8}h1{font-size:clamp(25px,4vw,38px);margin:10px 0}p{line-height:1.55}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px;margin:18px 0}
.card,section{background:#fff;border:1px solid #dbe4ee;border-radius:14px;padding:18px}
.metric{font-size:30px;font-weight:700;color:#0d6972}.label{font-size:12px;color:#485a72;text-transform:uppercase;letter-spacing:.08em}
section{margin:14px 0}h2{font-size:19px;margin:0 0 16px}select,input{font:inherit;border:1px solid #b8c8d7;border-radius:7px;padding:8px;margin:0 10px 12px 0}
article{border-top:1px solid #e2e8ef;padding:14px 0}article h3{font-size:15px;margin:8px 0;overflow-wrap:anywhere}.evidence{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}.evidence>div{background:#f3f6f9;padding:12px;border-radius:7px;font-size:13px}.evidence strong{color:#126067}.notice{background:#ffefd0;border:1px solid #e4c98e;border-radius:8px;padding:12px;color:#61420c;font-size:14px}.evidence li{margin:6px 0;overflow-wrap:anywhere}.evidence ul{padding-left:19px;margin-bottom:0}
.pill{display:inline-block;background:#dff5f2;color:#126067;padding:3px 8px;border-radius:5px;font-size:12px;margin-right:6px}
pre{white-space:pre-wrap;word-break:break-word;font-size:13px;background:#f3f6f9;padding:12px;border-radius:8px;max-height:400px;overflow:auto}
details{padding:6px}footer{font-size:12px;color:#52657a}
</style></head><body><main class="wrap"><header><div class="eyebrow">STQA · LOCAL ENGINEERING REVIEW · v0.2.0</div><h1>Engineering translation evidence</h1><p>Inspect flagged scientific tokens and formatting. A quiet report is not proof of correctness.</p></header>
<div class="metrics" id="metrics"></div><p class="notice">Review flags are evidence candidates, not proven errors. Match each token to its original passage before editing.</p><section><h2>Evidence findings</h2><label>Category <select id="filter"><option value="">All</option></select></label><label>Search <input id="search" placeholder="e.g. voltage"></label><div id="findings" aria-live="polite"></div></section>
<section><h2>Bilingual term-bank advisory</h2><p>Lexical candidates only. Multiple meanings and translations can be valid; inspect the context.</p><label>Status <select id="glossary-filter"><option value="">All</option><option value="preferred_candidate_seen">Preferred candidate seen</option><option value="alternative_candidate_seen">Alternative candidate seen</option><option value="no_listed_candidate_seen">No listed candidate seen</option></select></label><label>Term search <input id="glossary-search" placeholder="English or فارسی"></label><div id="glossary-results"></div></section><section><h2>Document extraction and layout</h2><div id="documents"></div></section><section><h2>Interpretation limits</h2><p id="disclaimer"></p><p>PDF reading order, missing glyphs, raster equations, and paragraph alignment may cause false alarms. No data leaves this report.</p></section>
<footer>Standalone report · JavaScript reads embedded JSON only · review before sharing.</footer></main>
<script type="application/json" id="data">"""+payload+"""</script><script>
"use strict";
const report=JSON.parse(document.getElementById("data").textContent), comp=report.comparison||{}, arr=Array.isArray(comp.findings)?comp.findings:[];
function el(tag,text,cls){const x=document.createElement(tag);if(text!==undefined)x.textContent=String(text);if(cls)x.className=cls;return x}
const M=document.getElementById("metrics");
for(const [label,value] of [["Source blocks",report.source.block_count],["Target blocks",report.target.block_count],["Evidence findings",arr.length],["RTL / layout flags",(report.target.audit?.issues||[]).length],["Scan candidates",(report.source.audit?.scan_candidate_pages||[]).length],["Term advisories",report.glossary?.summary?.matched_entries||0]]){let c=el("div",undefined,"card");c.append(el("div",value,"metric"),el("div",label,"label"));M.append(c)}
let filter=document.getElementById("filter");for(const k of [...new Set(arr.map(x=>x.category||x.type||"review"))].sort()){let o=el("option",k);o.value=k;filter.append(o)}
function evidence(f,side){const c=el("div");c.append(el("strong",side==="source"?"SOURCE PDF":"TARGET DOCX"));const items=f[side]||[],doc=report[side];
if(!items.length){c.append(el("p","No matching evidence on this side."));return c}
let ul=el("ul");for(const x of items.slice(0,8)){const prov=doc.provenance?.find(z=>z.block_index===x.block)||{},location=prov.page?"Page "+prov.page:prov.location||"block "+(Number(x.block)+1);ul.append(el("li",(x.token||x.signature||"token")+" · "+location))}
if(items.length>8)ul.append(el("li","+"+(items.length-8)+" more candidates in details"));c.append(ul);return c}
function show(){const box=document.getElementById("findings");box.replaceChildren();const query=document.getElementById("search").value.toLowerCase();
let rows=arr.filter(x=>(!filter.value||(x.category||x.type||"review")===filter.value)&&JSON.stringify(x).toLowerCase().includes(query));
if(!rows.length){box.append(el("p","No matching findings. Open the raw summary and extraction warnings below."))}
for(const f of rows){let a=el("article");a.append(el("span",f.severity||"review","pill"),el("span",f.category||f.type||"review","pill"),el("h3",f.message||f.description||"Evidence needs review"));
let ev=el("div",undefined,"evidence");ev.append(evidence(f,"source"),evidence(f,"target"));a.append(ev);let raw=el("details");raw.append(el("summary","Evidence data"),el("pre",JSON.stringify(f,null,2)));a.append(raw);box.append(a)}
let d=el("details");d.append(el("summary","Complete comparison evidence"),el("pre",JSON.stringify(comp,null,2)));box.append(d)}
filter.addEventListener("change",show);document.getElementById("search").addEventListener("input",show);show();
for(const [name,obj] of [["Source "+String(report.source.format||"document").toUpperCase(),report.source],["Target DOCX",report.target]]){let d=el("details");d.open=false;d.append(el("summary",name),el("pre",JSON.stringify(obj.audit||{},null,2)),el("pre",JSON.stringify(obj.warnings||[],null,2)));document.getElementById("documents").append(d)}
document.getElementById("disclaimer").textContent=report.disclaimer;
const g=report.glossary, gf=document.getElementById("glossary-filter"), gs=document.getElementById("glossary-search");
function showGlossary(){
 const box=document.getElementById("glossary-results");box.replaceChildren();
 if(!g){box.append(el("p","Glossary disabled for this report."));return}
 const q=gs.value.toLowerCase();const rows=(g.advisories||[]).filter(x=>(!gf.value||x.status===gf.value)&&JSON.stringify(x).toLowerCase().includes(q));
 if(!rows.length)box.append(el("p","No matching glossary candidates. The absence of matches is not a correctness guarantee."));
 for(const x of rows){const a=el("article"),status=x.status.replaceAll("_"," ");a.append(el("span",status,"pill"),el("span",x.domain,"pill"),el("h3",x.term_en));
 if(x.context_ambiguous)a.append(el("p","Other context candidates exist; inspect the source."));
 a.append(el("p","Preferred: "+x.preferred_fa.join(" | ")),el("p","Alternatives: "+(x.alternatives_fa||[]).join(" | ")),el("p",x.definition_en),el("p",x.notes_fa));
 const d=el("details");d.append(el("summary","Context and lexical evidence"),el("pre",JSON.stringify(x,null,2)));a.append(d);box.append(a)}
}
gf.addEventListener("change",showGlossary);gs.addEventListener("input",showGlossary);showGlossary();
</script></body></html>"""
