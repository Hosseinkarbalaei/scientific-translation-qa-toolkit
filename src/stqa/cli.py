"""Stable command-line interface: compare, batch, trace."""
from __future__ import annotations
import argparse,json,re,sys
from pathlib import Path
from . import __version__
from .report import render_html,run_comparison

def _write(path:Path,data:str,force=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w" if force else "x",encoding="utf-8") as f:f.write(data)

def _json(report:dict)->str:
    return json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n"

def _ensure_distinct(paths:list[Path|None],inputs:list[Path],force:bool):
    outs=[x.resolve() for x in paths if x is not None]
    if len(outs)!=len(set(outs)):raise ValueError("Output locations must be distinct.")
    if set(outs)&{p.resolve() for p in inputs}:raise ValueError("Refusing to overwrite an input file.")
    if not force:
        for p in outs:
            if p.exists():raise FileExistsError(f"Output exists: {p.name}; pass --force to replace it.")

def compare(args):
    source,target=Path(args.source),Path(args.target)
    dest=Path(args.out);html=Path(args.html) if args.html else None
    _ensure_distinct([dest,html],[source,target]+([Path(args.glossary_file)] if args.glossary_file else []),args.force)
    result=run_comparison(source,target,glossary_file=args.glossary_file,domains=args.domain,include_glossary=not args.no_glossary)
    _write(dest,_json(result),args.force)
    if html:_write(html,render_html(result),args.force)
    print(f"Review report written: {dest.name}")
    return 0

def batch(args):
    manifest=Path(args.manifest)
    rows=json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(rows,list) or not rows:raise ValueError("Batch manifest must be a nonempty JSON array.")
    ids=set();base=manifest.resolve().parent;out=Path(args.out_dir)
    plan=[]
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}",row["id"]):raise ValueError("Each batch job needs a safe, unique id (letters/digits/_/-).")
        job=row["id"]
        if job in ids or job=="index":raise ValueError("Duplicate or reserved batch id: "+job)
        ids.add(job)
        if not isinstance(row.get("source"),str) or not isinstance(row.get("target"),str):raise ValueError("Each job must contain source and target paths.")
        plan.append((job,base/row["source"],base/row["target"]))
    inputs=[manifest]+[f for _,src,tgt in plan for f in (src,tgt)]+([Path(args.glossary_file)] if args.glossary_file else [])
    paths=[out/"index.json"]+[out/(i+ext) for i,_,_ in plan for ext in (".json",".html")]
    _ensure_distinct(paths,inputs,args.force)
    statuses=[]
    for name,source,target in plan:
        try:
            result=run_comparison(source,target,glossary_file=args.glossary_file,domains=args.domain,include_glossary=not args.no_glossary)
            _write(out/(name+".json"),_json(result),args.force)
            _write(out/(name+".html"),render_html(result),args.force)
            statuses.append({"id":name,"status":"complete","json":name+".json","html":name+".html"})
        except (OSError,ValueError,RuntimeError,ImportError) as exc:
            statuses.append({"id":name,"status":"error","error_type":type(exc).__name__})
    _write(out/"index.json",_json({"schema_version":"1.0","jobs":statuses}),args.force)
    print(f"Batch complete: {sum(x['status']=='complete' for x in statuses)}/{len(statuses)}.")
    return 1 if any(x["status"]=="error" for x in statuses) else 0

def trace(args):
    from .trace import trace_image
    source=Path(args.input);dest=Path(args.out);metrics=Path(args.metrics)
    _ensure_distinct([dest,metrics],[source],args.force)
    dest.parent.mkdir(parents=True,exist_ok=True)
    result=trace_image(source,dest,threshold=args.threshold,invert=args.invert,simplify=args.simplify,verify=args.verify)
    _write(metrics,_json(result),args.force)
    print(f"Vector trace written: {dest.name}; consult validation evidence.")
    return 0


def glossary_cmd(args):
    from .glossary import load_glossary,glossary_search,export_glossary,glossary_check,GLOSSARY_VERSION
    entries=load_glossary(args.glossary_file)
    if args.glossary_action=="search":
        rows=glossary_search(entries,args.query,args.domain,args.limit)
        if args.json:print(_json({"glossary_version":GLOSSARY_VERSION,"matches":rows}),end="")
        else:
            for e in rows:print(f"{e['term_en']} [{e['domain']}] → {' | '.join(e['preferred_fa'])}  ({e['id']})")
            print(f"{len(rows)} candidate(s); terminology is context-dependent.")
    elif args.glossary_action=="export":
        dest=Path(args.out)
        _ensure_distinct([dest],[Path(args.glossary_file)] if args.glossary_file else [],args.force)
        _write(dest,export_glossary(entries,args.format),args.force)
        print(f"Exported {len(entries)} entries.")
    elif args.glossary_action=="validate":
        print(f"Valid glossary: {len(entries)} entries; version {GLOSSARY_VERSION}.")
    elif args.glossary_action=="check":
        from .documents import read_pdf,read_docx
        source,target=Path(args.source),Path(args.target)
        if source.suffix.lower() not in (".pdf",".docx") or target.suffix.lower()!=".docx":raise ValueError("Source PDF/DOCX and target DOCX required.")
        dest=Path(args.out);_ensure_distinct([dest],[source,target]+([Path(args.glossary_file)] if args.glossary_file else []),args.force)
        a=(read_pdf if source.suffix.lower()==".pdf" else read_docx)(source)
        b=read_docx(target)
        result=glossary_check(a["blocks"],b["blocks"],entries,args.domain)
        result["source_provenance"]=a["provenance"];result["target_provenance"]=b["provenance"]
        _write(dest,_json(result),args.force);print(f"Term-bank advisory: {result['summary']['matched_entries']} entries matched.")
    return 0

def glossary_args(q):
    q.add_argument("--glossary-file",help="Optional validated JSON or CSV replacement glossary")
    q.add_argument("--domain",action="append",help="Limit glossary domain; repeatable")
    q.add_argument("--no-glossary",action="store_true",help="Disable glossary advisory")

def segment_cmd(args):
    from .segments import segment_docx
    source=Path(args.input);dest=Path(args.out)
    if source.suffix.lower()!=".docx":raise ValueError("DOCX input required for segmentation.")
    _ensure_distinct([dest],[source],args.force)
    result=segment_docx(source)
    _write(dest,_json(result),args.force)
    print(f"Segments written: {dest.name} ({result['summary']['segment_count']} segments, "
          f"{result['summary']['protected_count']} protected nodes).")
    return 0

def job_cmd(args):
    from .jobs import create_job,validate_job
    if args.job_action=="init":
        from .segments import segment_docx
        source=Path(args.input);dest=Path(args.out)
        if source.suffix.lower()!=".docx":raise ValueError("DOCX input required to start a translation job.")
        _ensure_distinct([dest],[source],args.force)
        job=create_job(segment_docx(source),args.source_language,args.target_language)
        _write(dest,_json(job),args.force)
        print(f"Translation job written: {dest.name} ({len(job['segments'])} segments to translate).")
        return 0
    if args.job_action=="translate":
        from .adapters import get_adapter,run_adapter
        job_path=Path(args.input);dest=Path(args.out)
        _ensure_distinct([dest],[job_path]+([Path(args.file)] if args.file else []),args.force)
        job=json.loads(job_path.read_text(encoding="utf-8"))
        if not isinstance(job,dict):raise ValueError("Translation job must be a JSON object.")
        mapping=json.loads(Path(args.file).read_text(encoding="utf-8")) if args.file else None
        adapter=get_adapter(args.adapter,mapping)
        disclosure=adapter.disclosure()
        print(f"Adapter {disclosure['adapter']}: sends data externally={disclosure['sends_data_externally']}; "
              f"cost={disclosure['cost']}; data={disclosure['data_sent']}.")
        result=run_adapter(job,adapter,only_pending=not args.all)
        _write(dest,_json(job),args.force)
        print(f"Draft translations filled: {result['filled_count']}; coverage {result['summary']['coverage_percent']}%. "
              "Review every segment before applying.")
        return 0
    if args.job_action=="apply":
        from .apply import apply_job
        source=Path(args.source);job_path=Path(args.job);dest=Path(args.out)
        report=Path(args.report) if args.report else None
        if source.suffix.lower()!=".docx" or dest.suffix.lower()!=".docx":raise ValueError("Source and output DOCX required to apply a translation job.")
        _ensure_distinct([dest,report],[source,job_path],args.force)
        job=json.loads(job_path.read_text(encoding="utf-8"))
        if not isinstance(job,dict):raise ValueError("Translation job must be a JSON object.")
        result=apply_job(source,job,dest,equation_digits=args.equation_digits,
                         use_persian_digits=not args.latin_digits,theme=args.theme,
                         cover_title=args.cover_title,cover_author=args.cover_author or "",
                         cover_subject=args.cover_subject or "",
                         vectorize_figures=args.vectorize_figures)
        if report:_write(report,_json(result),args.force)
        print(f"Translated DOCX written: {dest.name} ({result['summary']['applied_count']} applied, "
              f"{result['summary']['skipped_count']} skipped).")
        return 0
    source=Path(args.input);dest=Path(args.out)
    _ensure_distinct([dest],[source],args.force)
    job=json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(job,dict):raise ValueError("Translation job must be a JSON object.")
    result=validate_job(job)
    _write(dest,_json(result),args.force)
    s=result["summary"]
    print(f"Job validation: {s['translated_count']}/{s['segment_count']} translated, "
          f"{s['error_count']} error(s), {s['warning_count']} warning(s).")
    return 0 if result["valid"] else 1

def lab_cmd(args):
    from .lab import build_lab
    source=Path(args.source);job_path=Path(args.job);dest=Path(args.out)
    if source.suffix.lower()!=".docx":raise ValueError("DOCX source required for Paper-to-Lab.")
    _ensure_distinct([dest],[source,job_path],args.force)
    job=json.loads(job_path.read_text(encoding="utf-8"))
    if not isinstance(job,dict):raise ValueError("Translation job must be a JSON object.")
    result=build_lab(source,job,dest)
    print(f"Paper-to-Lab written: {dest.name} ({result['segment_count']} segments, "
          f"models: {', '.join(result['models_used']) or 'none detected'}, "
          f"{result['glossary_terms']} glossary terms). Offline, no data sent.")
    return 0

def web_cmd(args):
    from .web import serve
    return serve(args.port)

def parser():
    p=argparse.ArgumentParser(prog="stqa",description="Local scientific translation evidence review, not a certification.")
    p.add_argument("--version",action="version",version=__version__)
    s=p.add_subparsers(dest="command",required=True)
    q=s.add_parser("compare",help="Compare one PDF or DOCX with one translated DOCX")
    q.add_argument("source");q.add_argument("target");q.add_argument("--out",required=True);q.add_argument("--html");q.add_argument("--force",action="store_true");glossary_args(q);q.set_defaults(func=compare)
    q=s.add_parser("batch",help="Process a manifest of independent PDF/DOCX jobs")
    q.add_argument("manifest");q.add_argument("--out-dir",required=True);q.add_argument("--force",action="store_true");glossary_args(q);q.set_defaults(func=batch)
    q=s.add_parser("trace",help="Trace line-art raster into SVG and a validation report")
    q.add_argument("input");q.add_argument("--out",required=True);q.add_argument("--metrics",required=True);q.add_argument("--threshold",type=int);q.add_argument("--invert",action="store_true");q.add_argument("--simplify",type=float,default=0.0);q.add_argument("--verify",action="store_true",help="Optional independent Inkscape rendering");q.add_argument("--force",action="store_true");q.set_defaults(func=trace)
    q=s.add_parser("glossary",help="Search, export, validate or check editable EN/FA engineering terminology")
    g=q.add_subparsers(dest="glossary_action",required=True)
    q=g.add_parser("search");q.add_argument("query");q.add_argument("--domain",action="append");q.add_argument("--limit",type=int,default=50);q.add_argument("--json",action="store_true");q.add_argument("--glossary-file");q.set_defaults(func=glossary_cmd)
    q=g.add_parser("export");q.add_argument("--out",required=True);q.add_argument("--format",choices=["json","csv"],default="json");q.add_argument("--force",action="store_true");q.add_argument("--glossary-file");q.set_defaults(func=glossary_cmd)
    q=g.add_parser("validate");q.add_argument("--glossary-file");q.set_defaults(func=glossary_cmd)
    q=g.add_parser("check");q.add_argument("source");q.add_argument("target");q.add_argument("--out",required=True);q.add_argument("--domain",action="append");q.add_argument("--force",action="store_true");q.add_argument("--glossary-file");q.set_defaults(func=glossary_cmd)
    q=s.add_parser("segment",help="Inventory DOCX paragraph/run segments and protected nodes, without translating")
    q.add_argument("input");q.add_argument("--out",required=True);q.add_argument("--force",action="store_true");q.set_defaults(func=segment_cmd)
    q=s.add_parser("job",help="Create and validate editable translation jobs from DOCX segments")
    g=q.add_subparsers(dest="job_action",required=True)
    q=g.add_parser("init");q.add_argument("input");q.add_argument("--out",required=True);q.add_argument("--source-language",default="en");q.add_argument("--target-language",default="fa");q.add_argument("--force",action="store_true");q.set_defaults(func=job_cmd)
    q=g.add_parser("validate");q.add_argument("input");q.add_argument("--out",required=True);q.add_argument("--force",action="store_true");q.set_defaults(func=job_cmd)
    q=g.add_parser("translate");q.add_argument("input");q.add_argument("--out",required=True);q.add_argument("--adapter",choices=["manual","glossary","file"],default="glossary");q.add_argument("--file");q.add_argument("--all",action="store_true",help="Also redo segments that already have target text");q.add_argument("--force",action="store_true");q.set_defaults(func=job_cmd)
    q=g.add_parser("apply");q.add_argument("source");q.add_argument("job");q.add_argument("--out",required=True);q.add_argument("--report");q.add_argument("--equation-digits",choices=["fa","en"],default="fa",help="Digits inside Word equations (default: Persian)");q.add_argument("--latin-digits",action="store_true",help="Keep Latin digits in prose instead of Persian digits");q.add_argument("--theme",choices=["none","ocean","sunset","forest","royal"],default="none",help="Colour theme for headings, equations and notes");q.add_argument("--cover-title",help="Add a Persian book cover page with this title");q.add_argument("--cover-author");q.add_argument("--cover-subject");q.add_argument("--vectorize-figures",action="store_true",help="Extract figures, trace SVG copies and embed them beside originals");q.add_argument("--force",action="store_true");q.set_defaults(func=job_cmd)
    q=s.add_parser("lab",help="Build an offline Paper-to-Lab HTML: translation beside live equation models")
    q.add_argument("source");q.add_argument("job");q.add_argument("--out",required=True);q.add_argument("--force",action="store_true");q.set_defaults(func=lab_cmd)
    q=s.add_parser("serve",help="Launch optional local-only QA workspace, not translation")
    q.add_argument("--port",type=int,default=8765);q.set_defaults(func=web_cmd)
    return p

def main(argv=None):
    args=parser().parse_args(argv)
    try:return args.func(args)
    except (OSError,ValueError,RuntimeError,ImportError) as exc:
        print(f"stqa: {exc}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
