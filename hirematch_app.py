"""HireMatch local web application. Start with python hirematch_app.py.

No hosted service: binds to loopback and uses local model artifacts.
"""
from __future__ import annotations
import csv
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from src.person3_app_utils import MAX_REQUEST, parse_payload, public_report
from src.application_agent import ApplicationSession, validated_fields, validated_attachment
from src.application_browser import ApplicationBrowser

ROOT=Path(__file__).resolve().parent
WEB=ROOT/"web"
_LOCK=threading.Lock()
_AGENT=None
_DEVICE="not loaded"
APPLICATION=ApplicationSession()
BROWSER=ApplicationBrowser()

def status():
    metrics=ROOT/"results"/"metrics"
    rows=[]
    p=metrics/"model_comparison.csv"
    if p.is_file():
        try:
            with p.open(encoding="utf-8-sig",newline="") as f:
                for r in csv.DictReader(f):
                    rows.append({k:r.get(k,"") for k in ("model","accuracy","f1_macro","validation_f1","test_rows")})
        except (OSError,ValueError):pass
    knowledge={}
    try:
        k=json.loads((metrics/"rag_retrieval_smoke.json").read_text(encoding="utf-8-sig"))
        knowledge={x:k.get(x) for x in ("occupations","chunks","embedding_dimension")}
    except (OSError,ValueError):pass
    return {"model_ready":(ROOT/"models/hirematch_sbert_final/model.safetensors").is_file()
            and (ROOT/"models/sbert_finetuned_thresholds.json").is_file(),
            "knowledge_ready":(ROOT/"data/processed/career_knowledge.jsonl").is_file(),
            "snapshot_sources":["MENA / Apify","Remotive","Jobicy","Arbeitnow"],
            "device":_DEVICE,"knowledge":knowledge,"benchmark":rows}

def analyze(payload):
    global _AGENT,_DEVICE
    req,refresh,contacts=parse_payload(payload,include_contacts=True)
    with _LOCK:
        if _AGENT is None:
            if os.name=="nt" and Path("D:/AI_Cache").is_dir():
                os.environ.setdefault("HF_HOME",r"D:\AI_Cache\huggingface")
                os.environ.setdefault("TORCH_HOME",r"D:\AI_Cache\torch")
            import torch
            from src.rag_engine import CareerRetriever
            from src.person3_models import FrozenJobMatcher
            from src.job_api import JobRepository
            from src.person3_agent import CareerAgent
            device="cuda" if torch.cuda.is_available() else "cpu"
            # Remove a source using HIREMATCH_SOURCES if not permitted for the intended use.
            sources=tuple(s.strip() for s in os.environ.get("HIREMATCH_SOURCES","mena,remotive,jobicy,arbeitnow").split(",") if s.strip())
            retriever=CareerRetriever(ROOT/"data/processed/career_knowledge.jsonl",
                ROOT/"models/career_vector_index",device=device,
                batch_size=16 if device=="cuda" else 8,local_files_only=True)
            retriever.prepare()
            matcher=FrozenJobMatcher(ROOT,device=device,batch_size=8)
            _AGENT=CareerAgent(JobRepository(ROOT,permitted_sources=sources),matcher,retriever)
            _DEVICE=device
        t=time.perf_counter()
        result=public_report(_AGENT.run(req,refresh=refresh))
        result["device"]=_DEVICE
        result["seconds"]=round(time.perf_counter()-t,3)
        result["application_context"]=APPLICATION.set_analysis(result,req.profile,contacts)
        return result

FILES={"/":("index.html","text/html; charset=utf-8"),
       "/app.css":("app.css","text/css; charset=utf-8"),
       "/app.js":("app.js","application/javascript; charset=utf-8"),
       "/application-demo":("application-demo.html","text/html; charset=utf-8")}

class Handler(BaseHTTPRequestHandler):
    server_version="HireMatchLocal"
    def log_message(self,format,*args):
        # Do not log request bodies or potentially user-provided paths.
        pass
    def _send(self,code,body,content_type):
        self.send_response(code)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)
    def _json(self,code,obj):
        self._send(code,json.dumps(obj,ensure_ascii=False,allow_nan=False).encode(),"application/json; charset=utf-8")
    def _valid_host(self):
        return self.headers.get("Host","").lower() in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}
    def do_GET(self):
        if not self._valid_host():return self._json(403,{"error":"Local access only."})
        path=urlsplit(self.path).path
        if path=="/api/status":return self._json(200,status())
        if path=="/api/application/status":return self._json(200,{**BROWSER.status(),"approval_state":APPLICATION.state,"audit":list(APPLICATION.audit)})
        if path not in FILES:return self._json(404,{"error":"Not found."})
        name,ct=FILES[path]
        return self._send(200,(WEB/name).read_bytes(),ct)
    def do_POST(self):
        if not self._valid_host():return self._json(403,{"error":"Local access only."})
        origin=self.headers.get("Origin","")
        if origin and origin not in {f"http://127.0.0.1:{self.server.server_port}",f"http://localhost:{self.server.server_port}"}:
            return self._json(403,{"error":"Cross-origin requests are not permitted."})
        path=urlsplit(self.path).path
        routes={"/api/analyze","/api/application/draft","/api/application/demo","/api/application/open","/api/application/scan","/api/application/fill_scanned","/api/application/fill","/api/application/decline","/api/application/close"}
        if path not in routes:return self._json(404,{"error":"Not found."})
        if self.headers.get_content_type()!="application/json" or self.headers.get("X-HireMatch-Local")!="1":
            return self._json(415,{"error":"Expected a local JSON request."})
        try:length=int(self.headers.get("Content-Length","0"))
        except ValueError:return self._json(400,{"error":"Invalid request length."})
        if not 0<length<=MAX_REQUEST:return self._json(413,{"error":"Request exceeds 8 MB."})
        try:
            payload=json.loads(self.rfile.read(length))
            if not isinstance(payload,dict):raise ValueError("Invalid request.")
            if path=="/api/analyze":
                if APPLICATION.state=="approved":raise ValueError("Close the active application browser before a new analysis.")
                result=analyze(payload)
            elif path=="/api/application/demo":
                result=APPLICATION.prepare_demo()
            elif path=="/api/application/draft":
                result=APPLICATION.prepare(payload.get("context"),payload.get("job_id"))
            elif path=="/api/application/open":
                context,job=payload.get("context"),payload.get("job_id")
                url=APPLICATION.approve(context,job)
                demo_url=f"http://127.0.0.1:{self.server.server_port}/application-demo" if job=="demo-application" else None
                result=BROWSER.send("open",url=demo_url or url,demo_url=demo_url)
            elif path=="/api/application/scan":
                fields=validated_fields(payload.get("fields"))
                observed=BROWSER.status()
                observed_revision=observed.get("page_revision")
                if observed.get("state") not in ("ready","error") or not observed.get("page_supported") or not observed_revision or payload.get("page_revision")!=observed_revision:
                    raise ValueError("Wait for the official form, then confirm the current destination.")
                APPLICATION.check_scan(payload.get("context"),payload.get("job_id"))
                result=BROWSER.send("scan",page_revision=observed_revision,fields=fields)
            elif path=="/api/application/fill_scanned":
                from src.form_agent import validate_answers
                observed=BROWSER.status()
                page_revision=payload.get("page_revision")
                if observed.get("state") not in ("ready","error") or not page_revision or page_revision!=observed.get("page_revision") or page_revision!=observed.get("scan_revision"):
                    raise ValueError("The form changed. Scan it again.")
                answers=validate_answers(payload.get("answers"),observed.get("questions",[]))
                attachment=validated_attachment(payload.get("attachment"))
                APPLICATION.check_fill(payload.get("context"),payload.get("job_id"))
                result=BROWSER.send("fill_scanned",page_revision=page_revision,answers=answers,attachment=attachment)
            elif path=="/api/application/fill":
                fields=validated_fields(payload.get("fields"))
                attachment=validated_attachment(payload.get("attachment"))
                page_revision=payload.get("page_revision")
                observed=BROWSER.status()
                if observed["state"] not in ("ready","error") or not observed.get("page_supported") or not page_revision or page_revision!=observed.get("page_revision"):
                    raise ValueError("Confirm the current application page before filling.")
                APPLICATION.check_fill(payload.get("context"),payload.get("job_id"))
                result=BROWSER.send("fill",page_revision=page_revision,fields=fields,attachment=attachment)
            elif path in ("/api/application/decline","/api/application/close"):
                if BROWSER.status()["state"] in ("opening","scanning","filling","closing"):
                    raise ValueError("Wait until the current browser action finishes.")
                result=APPLICATION.decline(payload.get("context"),payload.get("job_id"))
                if BROWSER.status()["state"] not in ("idle","closed"):
                    BROWSER.send("close")
            return self._json(200,result)
        except ValueError as e:
            return self._json(400,{"error":str(e)})
        except FileNotFoundError:
            return self._json(503,{"error":"Model or knowledge artifacts are missing. Complete notebooks 04, 05 and 07 first."})
        except Exception as e:
            print("Analysis failed:",type(e).__name__,flush=True)
            return self._json(500,{"error":"Model execution failed. Check the terminal and confirm the GPU environment and model cache."})

if __name__=="__main__":
    port=int(os.environ.get("HIREMATCH_PORT","8765"))
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    print(f"HireMatch running at http://127.0.0.1:{port}",flush=True)
    print("Local only. Press Ctrl+C to stop.",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
