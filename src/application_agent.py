"""Human-in-the-loop applicant form drafting and approval state.
No application is submitted. No personal information is written to disk.
"""
from __future__ import annotations
import base64
import binascii
import hashlib
import ipaddress
import re
import secrets
import threading
from pathlib import Path
from urllib.parse import urlsplit
from src.person3_app_utils import MAX_UPLOAD

_FIELDS={"first_name":100,"last_name":100,"full_name":200,"email":254,"phone":80,"cover_letter":8000,"linkedin":500,"portfolio":500,
         "city":150,"country":150,"degree":200,"university":250,"major":200,"graduation_year":20,"current_title":200,"employer":250,
         "years_experience":20,"skills":3000,"profile_summary":3000,"experience":4000,"motivation":3000}

def public_https(url):
    try:
        u=urlsplit(url)
        host=u.hostname or ""
        if u.scheme!="https" or not host or u.username or u.password or u.port not in (None,443):
            return False
        if host=="localhost" or "." not in host or host.endswith((".localhost",".local",".internal",".test")):
            return False
        try:
            ipaddress.ip_address(host)
            return False  # no literal IP destinations
        except ValueError:pass
        return True
    except (ValueError,TypeError):return False

def revision(url):
    return hashlib.sha256(url.encode()).hexdigest()

def origin_of(url):
    u=urlsplit(url)
    return f"{u.scheme}://{u.netloc}"

def draft_for(job,profile):
    role=job.get("title") or "the advertised position"
    employer=job.get("company") or "your team"
    # Do not invent qualifications; keep a short exact excerpt for review.
    excerpt=profile[:550].strip()
    if len(profile)>550 and " " in excerpt:
        excerpt=excerpt.rsplit(" ",1)[0]+"…"
    message=f"Dear Hiring Team,\n\nI am interested in the {role} opportunity at {employer}."
    if excerpt:
        message+="\n\nMy profile includes the following background: "+excerpt
    message+="\n\nI would welcome the opportunity to discuss my experience and the role. Thank you for your consideration.\n"
    return {**{k:"" for k in _FIELDS},"cover_letter":message}

def validated_fields(value):
    if not isinstance(value,dict):raise ValueError("Invalid draft fields.")
    out={}
    for key,maxlen in _FIELDS.items():
        raw=value.get(key,"")
        if not isinstance(raw,str) or len(raw)>maxlen:raise ValueError("Invalid field: "+key)
        out[key]=raw.strip()
    if out["email"] and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",out["email"]):
        raise ValueError("Enter a valid email address.")
    for key in ("linkedin","portfolio"):
        if out[key] and not public_https(out[key]):raise ValueError("Use a public HTTPS link for "+key+".")
    if not out["full_name"] and out["first_name"] and out["last_name"]:
        out["full_name"]=out["first_name"]+" "+out["last_name"]
    return out

def validated_attachment(value):
    if value is None:return None
    if not isinstance(value,dict) or not isinstance(value.get("name"),str) or not isinstance(value.get("data"),str):
        raise ValueError("Invalid CV attachment.")
    name=Path(value["name"].replace("\\","/")).name
    ext=Path(name).suffix.lower()
    types={".pdf":"application/pdf",".docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",".txt":"text/plain"}
    if ext not in types or len(name)>180 or len(value["data"])>4*((MAX_UPLOAD+2)//3):
        raise ValueError("CV must be PDF, DOCX or TXT, at most 5 MB.")
    try:raw=base64.b64decode(value["data"],validate=True)
    except (ValueError,binascii.Error):raise ValueError("Invalid attachment encoding.")
    if not raw or len(raw)>MAX_UPLOAD:raise ValueError("Invalid attachment size.")
    if ext==".pdf" and not raw.startswith(b"%PDF-"):raise ValueError("Invalid PDF attachment.")
    if ext==".docx" and not raw.startswith(b"PK"):raise ValueError("Invalid DOCX attachment.")
    return {"name":name,"mimeType":types[ext],"buffer":raw}

class ApplicationSession:
    """Only a job from the most recent local analysis can be opened."""
    def __init__(self):
        self.lock=threading.RLock()
        self.context=""
        self.profile=""
        self.contacts={}
        self.background=""
        self.facts={}
        self.jobs={}
        self.selected=None
        self.state="idle"
        self.audit=[]

    def set_analysis(self,result,profile,contact_context=None):
        with self.lock:
            self.context=secrets.token_urlsafe(24)
            self.profile=profile[:550]
            cc=contact_context or {}
            self.contacts={k:str(v) for k,v in cc.get("fields",{}).items() if k in _FIELDS and k!="cover_letter" and v}
            self.background=str(cc.get("background") or "")[:700]
            self.facts={k:str(v)[:_FIELDS[k]] for k,v in cc.get("facts",{}).items() if k in _FIELDS and v and k not in ("first_name","last_name","full_name","email","phone","linkedin","portfolio","cover_letter")}
            self.jobs={j["job_id"]:dict(j) for j in result.get("direct_jobs",[])+result.get("alternative_jobs",[]) if j.get("job_id")}
            self.selected=None;self.state="idle";self.audit=[]
            return self.context

    def prepare(self,context,job_id):
        with self.lock:
            if self.state in ("approved","filling"):raise ValueError("Finish or close the current approved application first.")
            if context!=self.context or job_id not in self.jobs:raise ValueError("Run analysis again and choose a listed job.")
            job=self.jobs[job_id]
            self.selected=job_id;self.state="draft";self.audit=["Draft prepared"]
            fields=draft_for(job,self.background or self.profile)
            fields.update(self.contacts)
            fields.update(self.facts)
            return {"job":job,"fields":fields,"state":self.state,"autofilled_fields":list(self.contacts)}

    def prepare_demo(self):
        with self.lock:
            if self.state=="approved":raise ValueError("Close the current application first.")
            if not self.context:self.context=secrets.token_urlsafe(24)
            self.jobs["demo-application"]={"job_id":"demo-application","title":"Junior Data Analyst (demo only)","company":"Fictional Employer","job_url":"https://example.org/demo","fit_label":"Demo"}
            self.selected="demo-application";self.state="draft";self.audit=["Fictional demonstration draft prepared"]
            fields=draft_for(self.jobs[self.selected],"Fictional graduate with Python, SQL and analytics coursework.")
            fields.update(first_name="Alex",last_name="Example",full_name="Alex Example",email="alex@example.org",phone="0000000000",
                degree="Bachelor's",university="Fictional University",major="Computer Science",graduation_year="2026",
                skills="Python, SQL and data analysis",profile_summary="Fictional graduate with Python projects and statistics coursework.",
                experience="Completed a coursework data dashboard.",motivation="I want to apply my analytics coursework to an entry-level role.",years_experience="0",city="Cairo",country="Egypt")
            return {"job":self.jobs[self.selected],"fields":fields,"state":"draft","context":self.context}

    def approve(self,context,job_id):
        with self.lock:
            if context!=self.context or job_id!=self.selected or self.state!="draft":raise ValueError("Prepare a draft before approving.")
            job=self.jobs[job_id]
            if not public_https(job.get("job_url")):raise ValueError("Automatic assistance requires a public HTTPS listing. Open the original listing manually.")
            self.state="approved";self.audit.append("User approved opening the official listing")
            return job["job_url"]

    def decline(self,context,job_id):
        with self.lock:
            if context!=self.context or job_id!=self.selected:raise ValueError("Draft is no longer active.")
            self.audit.append("User closed application assistance" if self.state=="approved" else "User declined application assistance");self.state="declined"
            return {"state":self.state,"audit":list(self.audit)}

    def check_scan(self,context,job_id):
        with self.lock:
            if context!=self.context or job_id!=self.selected or self.state!="approved":raise ValueError("Approve opening the application first.")
            self.audit.append("User requested inspection of the visible application form")

    def check_fill(self,context,job_id):
        with self.lock:
            if context!=self.context or job_id!=self.selected or self.state!="approved":raise ValueError("Approve the application first.")
            self.audit.append("User approved filling selected fields on the confirmed page")
