"""Paper-to-Lab: turn a translated document into a living laboratory.

Given a source DOCX and its translation job, build one self-contained,
offline HTML page (Persian, RTL) that shows every segment beside its
translation, marks protected equations, attaches live engineering models
(sliders, chart, model-breakdown warnings) to the segments that mention
them, and lists the bilingual glossary terms actually used in the document.
No external requests, no tracking, no server.
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path

from .jobs import validate_job
from .models import detect_models, public_catalog
from .segments import segment_docx


def _document_glossary(segments: list[dict]) -> list[dict]:
    from .glossary import load_glossary

    text = "\n".join(segment["source_text"] for segment in segments).lower()
    used = []
    for entry in load_glossary():
        if entry["term_en"].lower() in text:
            used.append({
                "term_en": entry["term_en"],
                "preferred_fa": entry["preferred_fa"],
                "domain": entry["domain"],
            })
    return sorted(used, key=lambda item: item["term_en"].lower())


def build_lab_data(source_path, job: dict) -> dict:
    """Assemble everything the laboratory page needs, with validation."""
    source_path = Path(source_path)
    source_sha = hashlib.sha256(source_path.read_bytes()).hexdigest()
    if job.get("source", {}).get("sha256") != source_sha:
        raise ValueError("Translation job was created for a different source document (SHA-256 mismatch).")
    validation = validate_job(job)
    segmented = segment_docx(source_path)
    protected_by_id = {item["id"]: item for item in segmented["protected_inventory"]}

    segments = []
    models_used: list[str] = []
    for segment in job["segments"]:
        detected = detect_models(segment["source_text"] + " " + segment.get("target_text", ""))
        for model_id in detected:
            if model_id not in models_used:
                models_used.append(model_id)
        segments.append({
            "id": segment["id"],
            "location": segment["location"],
            "source_text": segment["source_text"],
            "target_text": segment.get("target_text", ""),
            "status": segment.get("status", "pending"),
            "protected": [protected_by_id[pid] for pid in segment.get("protected_ids", [])
                          if pid in protected_by_id],
            "models": detected,
        })

    return {
        "kind": "paper_to_lab",
        "source": {"filename": source_path.name, "sha256": source_sha},
        "source_language": job.get("source_language", "en"),
        "target_language": job.get("target_language", "fa"),
        "validation": validation,
        "segments": segments,
        "models_used": models_used,
        "catalog": [model for model in public_catalog() if model["id"] in models_used]
                   or public_catalog(),
        "glossary": _document_glossary(segments),
    }


_PAGE = """<!doctype html>
<html lang="fa" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Paper-to-Lab — آزمایشگاه زندهٔ سند</title>
<style>
:root{--bg:#0b1220;--card:#131e33;--line:#24365a;--text:#e8eefc;--muted:#9db1d6;--accent:#38bdf8;--warn:#fbbf24;--ok:#34d399}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.9 system-ui,Tahoma,sans-serif}
.wrap{max-width:1100px;margin:auto;padding:24px}header{padding:28px 0 8px}
h1{margin:0;font-size:clamp(26px,4vw,40px)}.sub{color:var(--muted)}
.stats{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}.stat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 16px}
.seg{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin:14px 0}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media(max-width:760px){.cols{grid-template-columns:1fr}}
.src{direction:ltr;text-align:left;color:var(--muted)}.tgt{font-size:17px}
.badge{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:0 10px;font-size:13px;color:var(--accent)}
.protected{color:var(--warn);font-size:14px}.pending{color:var(--warn)}
.lab{border-top:1px dashed var(--line);margin-top:14px;padding-top:14px}
.eq{direction:ltr;text-align:center;font-size:19px;color:var(--accent);margin:8px 0}
.ctrl{display:grid;grid-template-columns:170px 1fr 130px;gap:10px;align-items:center;margin:6px 0}
@media(max-width:640px){.ctrl{grid-template-columns:1fr}}
input[type=range]{width:100%}canvas{width:100%;height:220px;background:#0d1730;border:1px solid var(--line);border-radius:10px}
.out{font-size:20px;color:var(--ok)}.warnbox{background:#2a2110;border:1px solid var(--warn);color:#fde68a;border-radius:10px;padding:10px 14px;margin-top:10px;display:none}
table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid var(--line);padding:8px;text-align:right}
.en{direction:ltr;text-align:left}footer{color:var(--muted);padding:24px 0}
</style>
<main class="wrap">
<header><h1>🔬 Paper-to-Lab</h1>
<p class="sub">سند ترجمه‌شده، زنده است: هر قطعه کنار ترجمه‌اش، هر معادله یک آزمایش. آفلاین، بدون ارسال هیچ داده‌ای.</p>
<p class="sub" id="meta"></p></header>
<div class="stats" id="stats"></div>
<div id="segments"></div>
<section class="seg"><h2>واژه‌نامهٔ همین سند</h2><div id="glossary"></div></section>
<footer>مدل‌ها ساده و آموزشی‌اند؛ هشدار مرز اعتبار یعنی جایی که فیزیک واقعی از فرمول ساده جلو می‌زند. دقت ترجمه قضاوت انسانی است.</footer>
</main>
<script>
"use strict";
const DATA = __DATA__;
const KB=1.380649e-23, QE=1.602176634e-19, EPS0=8.8541878128e-12;
function evaluate(id,v){
  const warnings=[]; let y=0;
  if(id==="shockley_diode"){const vt=KB*v.temperature/QE;
    y=v.saturation_current*(Math.exp(Math.min(v.voltage/(v.ideality*vt),700))-1);
    if(v.voltage>0.9)warnings.push("مدل می‌شکند: مقاومت سری و تزریق سطح بالا جریان واقعی را محدود می‌کنند.");
    if(v.voltage<-0.5)warnings.push("شکست و نشت بایاس معکوس در این مدل ساده نیستند.");
    if(v.temperature>400)warnings.push("دمای بالا: Is ثابت دیگر واقع‌بینانه نیست.");}
  else if(id==="parallel_plate_capacitor"){const A=v.area_mm2*1e-6,d=v.distance_um*1e-6;
    y=EPS0*v.relative_permittivity*A/d;
    if(Math.sqrt(A)/d<10)warnings.push("مدل می‌شکند: میدان لبه‌ای ظرفیت واقعی را بیشتر می‌کند.");
    if(v.distance_um<1)warnings.push("فاصلهٔ زیر میکرون: زبری سطح و تونل‌زنی مدل کلاسیک را بی‌اعتبار می‌کنند.");}
  else if(id==="ohm_power"){y=v.voltage*v.voltage/v.resistance;
    if(y>1)warnings.push("توان بالای ۱ وات: گرمایش مقاومت را تغییر می‌دهد و قطعه آسیب می‌بیند.");
    if(v.resistance<10&&v.voltage>5)warnings.push("جریان بالا: مقاومت سیم و منبع را حساب کن.");}
  else if(id==="lc_resonance"){y=1/(2*Math.PI*Math.sqrt(v.inductance_uh*1e-6*v.capacitance_pf*1e-12));
    if(y>100e6)warnings.push("بالای ۱۰۰ مگاهرتز: ظرفیت پارازیتی و چیدمان برد فرکانس را جابه‌جا می‌کنند.");
    if(y<1000)warnings.push("فرکانس پایین: مقاومت سری سلف ضریب کیفیت را پایین می‌آورد.");}
  else if(id==="pn_depletion"){const head=v.built_in_voltage-v.bias_voltage;
    if(head<=0){y=0;warnings.push("مدل می‌شکند: بایاس مستقیم به پتانسیل داخلی رسیده است.");}
    else y=Math.sqrt(2*11.7*EPS0*head/QE*(1/(v.acceptor_cm3*1e6)+1/(v.donor_cm3*1e6)));
    if(v.bias_voltage<-5)warnings.push("بایاس معکوس زیاد: به شکست بهمنی/زنر نزدیک می‌شوی.");
    if(Math.max(v.donor_cm3,v.acceptor_cm3)>1e18)warnings.push("آلایش سنگین: تقریب‌های سادهٔ مدل ضعیف می‌شوند.");}
  return {y,warnings};
}
const fmt=x=>{if(x===0)return "0";const a=Math.abs(x);
  if(a>=0.01&&a<10000)return x.toPrecision(4).replace(/\\.?0+$/,"");
  return x.toExponential(3);};
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n;};

document.getElementById("meta").textContent =
  DATA.source.filename+" · "+DATA.source_language+" → "+DATA.target_language;
const s=DATA.validation.summary;
const stats=document.getElementById("stats");
[[s.segment_count,"قطعه"],[s.translated_count,"ترجمه‌شده"],[s.coverage_percent+"٪","پوشش"],
 [DATA.models_used.length,"مدل زنده"],[DATA.glossary.length,"اصطلاح"]].forEach(([v,l])=>{
  const d=el("div","stat");d.append(el("strong",null,String(v)),el("span",null," "+l));stats.append(d);});

const catalog={}; DATA.catalog.forEach(m=>catalog[m.id]=m);

function buildLab(model){
  const box=el("div","lab");
  box.append(el("h3",null,"🧪 "+model.title_fa));
  box.append(el("div","eq",model.equation));
  const values={}; model.parameters.forEach(p=>values[p.name]=p.default);
  const out=el("div","out"), warn=el("div","warnbox");
  const canvas=document.createElement("canvas"); canvas.width=900; canvas.height=300;
  function draw(){
    const sweep=model.parameters.find(p=>p.name===model.sweep);
    const pts=[]; const N=80;
    for(let i=0;i<N;i++){const f=i/(N-1);let x;
      if(sweep.min>0&&sweep.max/sweep.min>=100)x=sweep.min*Math.pow(sweep.max/sweep.min,f);
      else x=sweep.min+f*(sweep.max-sweep.min);
      const trial=Object.assign({},values); trial[model.sweep]=x;
      pts.push([x,evaluate(model.id,trial).y]);}
    const ctx=canvas.getContext("2d"); ctx.clearRect(0,0,900,300);
    let ymin=Math.min(...pts.map(p=>p[1])),ymax=Math.max(...pts.map(p=>p[1]));
    if(ymax===ymin)ymax=ymin+1;
    const logY=ymin>0&&ymax/ymin>100;
    const Y=y=>{const t=logY?(Math.log10(Math.max(y,ymin))-Math.log10(ymin))/(Math.log10(ymax)-Math.log10(ymin))
                           :(y-ymin)/(ymax-ymin); return 270-t*240;};
    ctx.strokeStyle="#38bdf8";ctx.lineWidth=2.5;ctx.beginPath();
    pts.forEach(([x,y],i)=>{const px=40+i/(N-1)*820; i?ctx.lineTo(px,Y(y)):ctx.moveTo(px,Y(y));});
    ctx.stroke();
    const cur=values[model.sweep];
    const f=(sweep.min>0&&sweep.max/sweep.min>=100)
      ? Math.log(cur/sweep.min)/Math.log(sweep.max/sweep.min)
      : (cur-sweep.min)/(sweep.max-sweep.min);
    const cx=40+Math.max(0,Math.min(1,f))*820;
    ctx.strokeStyle="#fbbf24";ctx.beginPath();ctx.moveTo(cx,20);ctx.lineTo(cx,280);ctx.stroke();
    ctx.fillStyle="#9db1d6";ctx.font="15px system-ui";
    ctx.fillText(fmt(ymax)+" "+model.output.unit,44,24);
    ctx.fillText(fmt(ymin)+" "+model.output.unit,44,292);
  }
  function refresh(){
    const r=evaluate(model.id,values);
    out.textContent=model.output.label_fa+" = "+fmt(r.y)+" "+model.output.unit;
    warn.style.display=r.warnings.length?"block":"none";
    warn.textContent=r.warnings.map(w=>"⚠️ "+w).join(" ");
    draw();
  }
  model.parameters.forEach(p=>{
    const row=el("div","ctrl");
    row.append(el("label",null,p.label_fa));
    const input=document.createElement("input");
    input.type="range";input.min=p.min;input.max=p.max;input.step=p.step;input.value=p.default;
    const val=el("span",null,fmt(p.default)+" "+p.unit);
    input.addEventListener("input",()=>{values[p.name]=parseFloat(input.value);
      val.textContent=fmt(values[p.name])+" "+p.unit;refresh();});
    row.append(input,val); box.append(row);
  });
  box.append(out,canvas,warn);
  refresh();
  return box;
}

const host=document.getElementById("segments");
DATA.segments.forEach(seg=>{
  const card=el("section","seg");
  const head=el("div");
  head.append(el("span","badge",seg.location),el("span",null," "),
              el("span","badge",seg.status));
  if(seg.protected.length)head.append(el("span",null," "),
    el("span","protected","🛡️ "+seg.protected.map(p=>p.kind).join("، ")));
  card.append(head);
  const cols=el("div","cols");
  cols.append(el("p","src",seg.source_text));
  if(seg.target_text)cols.append(el("p","tgt",seg.target_text));
  else cols.append(el("p","tgt pending","— هنوز ترجمه نشده —"));
  card.append(cols);
  seg.models.forEach(id=>{if(catalog[id])card.append(buildLab(catalog[id]));});
  host.append(card);
});

const g=document.getElementById("glossary");
if(!DATA.glossary.length)g.append(el("p",null,"اصطلاح شناخته‌شده‌ای در این سند پیدا نشد."));
else{const table=document.createElement("table");
  DATA.glossary.forEach(e=>{const tr=document.createElement("tr");
    tr.append(el("td","en",e.term_en),el("td",null,e.preferred_fa.join(" | ")),el("td",null,e.domain));
    table.append(tr);});
  g.append(table);}
</script></html>
"""


def render_lab_html(data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return _PAGE.replace("__DATA__", payload)


def build_lab(source_path, job: dict, out_path) -> dict:
    data = build_lab_data(source_path, job)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_lab_html(data), encoding="utf-8")
    return {
        "kind": "paper_to_lab_report",
        "output_filename": out_path.name,
        "segment_count": len(data["segments"]),
        "models_used": data["models_used"],
        "glossary_terms": len(data["glossary"]),
        "validation": data["validation"]["summary"],
    }
