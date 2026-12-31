"""Optional loopback-only QA workspace; NOT a translation engine.

No remote services, persistence, credentials or third-party web dependencies.
Uploaded inputs are processed in a temporary directory and removed after each request.
"""
from __future__ import annotations
import base64
import binascii
import html
import json
import secrets
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit,parse_qs

MAX_FILE_BYTES=5*1024*1024
MAX_REQUEST_BYTES=15*1024*1024

def _page(token:str)->str:
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>STQA local workspace</title><style>
body{background:#eef4f8;color:#142d42;font:16px system-ui;margin:0}.wrap{max-width:1000px;margin:auto;padding:24px}header{background:#163a52;color:white;padding:28px;border-radius:16px}h1{margin:0 0 8px;font-size:clamp(25px,4vw,38px)}section{background:white;padding:22px;border-radius:14px;margin:18px 0;border:1px solid #d2e0eb}label{display:block;margin:10px 0}input,button{font:inherit;padding:8px;max-width:100%;box-sizing:border-box}button{background:#0d6972;color:white;border:0;border-radius:7px;cursor:pointer}button:disabled{opacity:.45}a{color:#0d6972}li{margin:10px 0}iframe{width:100%;border:1px solid #ccd9e3;height:650px}small{color:#526576}#status{font-weight:600}.warning{background:#fff3da;padding:12px;border-radius:8px;color:#60400a}pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style><main class="wrap"><header><h1>Engineering translation QA workspace</h1><div>محیط محلی کنترل کیفیت ترجمهٔ مهندسی</div><p>Review an existing translation and explore the bilingual term bank. This is not a translation engine.</p></header>
<section><h2>Compare documents</h2><p class="warning">Files stay on this computer. This tool checks an existing translation; it cannot generate a translated Word file. Upload limit: 5 MiB each.</p>
<label>Source PDF or Word <input type="file" id="source" accept=".pdf,.docx"></label>
<label>Translated Word <input type="file" id="target" accept=".docx"></label>
<button id="run">Review documents</button><p id="status" role="status"></p>
<button id="save-json" disabled>Download JSON report</button> <button id="save-html" disabled>Download HTML report</button>
<iframe id="preview" title="Report preview" sandbox="allow-scripts" hidden></iframe></section>
<section><h2>Engineering term bank</h2><label>English / فارسی <input id="search" placeholder="donor, بهره, ..." maxlength="200"></label><button id="find">Search terms</button><div id="terms" aria-live="polite"></div></section>
<section><h2>Coming later</h2><p>Future opt-in source Word → translated Word workflow, with equation-preservation and human review gates. No such translation backend is implemented now.</p></section></main>
<script>
"use strict";const token="""+json.dumps(token)+""";
const byId=id=>document.getElementById(id);let last=null;
const text=(tag,value)=>{let n=document.createElement(tag);n.textContent=value;return n};
function asBase64(a){let out="";const u=new Uint8Array(a);for(let i=0;i<u.length;i+=32768)out+=String.fromCharCode(...u.subarray(i,i+32768));return btoa(out)}
async function pair(file){if(!file||file.size>5*1024*1024)throw Error("Select files no larger than 5 MiB each.");return {name:file.name,content:asBase64(await file.arrayBuffer())}}
async function response(r){const j=await r.json();if(!r.ok)throw Error(j.error||"Request failed");return j}
byId("run").addEventListener("click",async()=>{const status=byId("status");byId("run").disabled=true;byId("save-json").disabled=true;byId("save-html").disabled=true;byId("preview").hidden=true;last=null;
try {status.textContent="Reading files locally…";const source=await pair(byId("source").files[0]),target=await pair(byId("target").files[0]);last=await response(await fetch("/api/compare",{method:"POST",headers:{"Content-Type":"application/json","X-STQA-Token":token},body:JSON.stringify({source,target})}));status.textContent="Review ready; inspect evidence before editing.";byId("preview").srcdoc=last.html;byId("preview").hidden=false;byId("save-json").disabled=false;byId("save-html").disabled=false}
catch(e){status.textContent=e.message}finally{byId("run").disabled=false}});
function download(value,type,name){let a=document.createElement("a");const url=URL.createObjectURL(new Blob([value],{type}));a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
byId("save-json").addEventListener("click",()=>{if(last)download(JSON.stringify(last.report,null,2),"application/json","stqa-review.json")});
byId("save-html").addEventListener("click",()=>{if(last)download(last.html,"text/html","stqa-review.html")});
async function search(){let box=byId("terms");box.replaceChildren();try{let q=byId("search").value.trim();if(!q)throw Error("Enter a term.");let j=await response(await fetch("/api/glossary?q="+encodeURIComponent(q),{headers:{"X-STQA-Token":token}}));box.append(text("p",j.matches.length+" candidates"));let ul=text("ul","");for(const e of j.matches){let li=text("li",e.term_en+" ["+e.domain+"] → "+e.preferred_fa.join(" | "));li.append(text("p",e.definition_en),text("p",e.notes_fa));ul.append(li)}box.append(ul)}
catch(e){box.append(text("p",e.message))}}
byId("find").addEventListener("click",search);byId("search").addEventListener("keydown",e=>{if(e.key==="Enter")search()});
</script></html>"""

def _file(item:dict,allowed:set[str],dest:Path,name:str)->Path:
    if not isinstance(item,dict) or not isinstance(item.get("name"),str) or not isinstance(item.get("content"),str):
        raise ValueError("Invalid uploaded file.")
    suffix=Path(item["name"]).suffix.lower()
    if suffix not in allowed:raise ValueError("Unsupported document format.")
    try:data=base64.b64decode(item["content"],validate=True)
    except (binascii.Error,ValueError) as exc:raise ValueError("Invalid file encoding.") from exc
    if not data or len(data)>MAX_FILE_BYTES:raise ValueError("Each document must be nonempty and at most 5 MiB.")
    if suffix==".pdf" and not data.startswith(b"%PDF-"):raise ValueError("PDF signature mismatch.")
    if suffix==".docx" and not data.startswith(b"PK"):raise ValueError("DOCX signature mismatch.")
    path=dest/(name+suffix)
    path.write_bytes(data)
    return path

def create_server(port:int=8765):
    if not 0<=port<=65535:raise ValueError("Port must be between 0 and 65535.")
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass # avoid logging document/query contents
        def _host_ok(self):
            return self.headers.get("Host","")==f"127.0.0.1:{self.server.server_port}"
        def _authorized(self):
            return self._host_ok() and secrets.compare_digest(self.headers.get("X-STQA-Token",""),token)
        def _send(self,status,body,mime):
            self.send_response(status);self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer");self.send_header("Cross-Origin-Resource-Policy","same-origin")
            self.end_headers();self.wfile.write(body)
        def _json(self,status,obj):self._send(status,json.dumps(obj,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
        def do_GET(self):
            if not self._host_ok():self._json(403,{"error":"Loopback host required."});return
            u=urlsplit(self.path)
            if u.path=="/":
                self._send(200,_page(token).encode("utf-8"),"text/html; charset=utf-8");return
            if u.path=="/api/glossary":
                if not self._authorized():self._json(403,{"error":"Local workspace authorization required."});return
                q=parse_qs(u.query).get("q",[""])[0]
                if not q or len(q)>200:self._json(400,{"error":"Query must be 1–200 characters."});return
                from .glossary import load_glossary,glossary_search
                try:self._json(200,{"matches":glossary_search(load_glossary(),q,limit=20)})
                except ValueError:self._json(400,{"error":"Invalid query."})
                return
            self._json(404,{"error":"Not found."})
        def do_POST(self):
            if not self._authorized():self._json(403,{"error":"Local workspace authorization required."});return
            if self.path!="/api/compare":self._json(404,{"error":"Not found."});return
            if self.headers.get("Content-Type","").split(";")[0]!="application/json":self._json(415,{"error":"JSON request required."});return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<=MAX_REQUEST_BYTES:self._json(413,{"error":"Request exceeds permitted size."});return
                self.connection.settimeout(30)
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict):raise ValueError("Expected JSON object.")
                with tempfile.TemporaryDirectory(prefix="stqa-") as directory:
                    path=Path(directory)
                    source=_file(data.get("source"),{".pdf",".docx"},path,"source")
                    target=_file(data.get("target"),{".docx"},path,"target")
                    from .report import run_comparison,render_html
                    report=run_comparison(source,target)
                    self._json(200,{"report":report,"html":render_html(report)})
            except (ValueError,TypeError,KeyError,UnicodeDecodeError,TimeoutError):
                self._json(400,{"error":"Invalid or unsupported document request. Verify file format and size."})
            except Exception: # preserve privacy; no document tokens or path in error response
                self._json(422,{"error":"Document could not be processed. Inspect it locally using the CLI."})
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

def serve(port:int=8765):
    server=create_server(port)
    print(f"Local STQA QA workspace: http://127.0.0.1:{server.server_port} (Ctrl+C to stop)",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
    return 0
