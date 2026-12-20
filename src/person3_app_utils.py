"""Local-only, bounded CV parsing and application payload validation."""
from __future__ import annotations
import base64
import binascii
import io
import zipfile
from pathlib import Path
from src.person3_agent import CareerRequest, COUNTRIES, DOMAINS
from src.person3_models import clean_text
from src.cv_contacts import parse_cv_contacts

MAX_UPLOAD=5*1024*1024
MAX_TEXT=50_000
MAX_REQUEST=8*1024*1024

def extract_cv(name, data, *, raw=False):
    if not data or len(data)>MAX_UPLOAD:
        raise ValueError("Upload a non-empty file smaller than 5 MB.")
    ext=Path(name).suffix.lower()
    b=io.BytesIO(data)
    links=[]
    if ext==".txt":
        try:text=data.decode("utf-8-sig")
        except UnicodeDecodeError:raise ValueError("Save the text file as UTF-8.")
    elif ext==".pdf":
        try:
            from pypdf import PdfReader
            reader=PdfReader(b)
            if reader.is_encrypted:raise ValueError("Encrypted PDFs are not supported.")
            if len(reader.pages)>25:raise ValueError("Please upload a CV of at most 25 pages.")
            text="\n".join(p.extract_text() or "" for p in reader.pages)
            # Recognize hidden contact hyperlinks without opening any link.
            if raw:
                for page in reader.pages:
                    try:
                        annotations=page.get("/Annots")
                        if hasattr(annotations,"get_object"):annotations=annotations.get_object()
                        refs=list(annotations or [])[:120]
                    except Exception:refs=[]
                    for ref in refs:
                        try:
                            annot=ref.get_object()
                            action=annot.get("/A")
                            if action:
                                uri=action.get_object().get("/URI")
                                if uri and len(str(uri))<=500:links.append(str(uri))
                        except Exception:continue
        except ImportError:raise ValueError("Install pypdf, or paste profile text instead.")
        except ValueError:raise
        except Exception:raise ValueError("Could not read PDF text. Use a text-based PDF or paste your CV.")
    elif ext==".docx":
        try:
            with zipfile.ZipFile(b) as z:
                infos=z.infolist()
                if len(infos)>1000 or sum(i.file_size for i in infos)>25*1024*1024:
                    raise ValueError("DOCX content exceeds the safety limit.")
            b.seek(0)
            from docx import Document
            d=Document(b)
            parts=[x.text for x in d.paragraphs]
            for table in d.tables:
                for row in table.rows:
                    parts.extend(cell.text for cell in row.cells)
            text="\n".join(parts)
            if raw:
                for rel in d.part.rels.values():
                    try:
                        if rel.is_external and rel.reltype.endswith("/hyperlink"):links.append(str(rel.target_ref))
                    except Exception:continue
        except ImportError:raise ValueError("Install python-docx, or paste profile text instead.")
        except ValueError:raise
        except Exception:raise ValueError("Could not read DOCX. Paste the profile text instead.")
    else:
        raise ValueError("Supported CV formats: PDF, DOCX and UTF-8 TXT.")
    if len(text)>MAX_TEXT:raise ValueError("Extracted profile exceeds 50,000 characters.")
    if not clean_text(text):raise ValueError("No readable text found. Scanned PDFs require OCR outside this app.")
    return (text,links) if raw else clean_text(text)

def parse_payload(payload, *, include_contacts=False):
    if not isinstance(payload,dict):raise ValueError("Invalid request.")
    profile=payload.get("profile","")
    if not isinstance(profile,str):raise ValueError("Invalid profile text.")
    links=[]
    upload=payload.get("upload")
    if upload:
        if not isinstance(upload,dict) or not isinstance(upload.get("name"),str) or not isinstance(upload.get("data"),str):
            raise ValueError("Invalid file upload.")
        if len(upload["data"])>4*((MAX_UPLOAD+2)//3):
            raise ValueError("Upload exceeds 5 MB.")
        try:data=base64.b64decode(upload["data"],validate=True)
        except (ValueError,binascii.Error):raise ValueError("Invalid file encoding.")
        if profile.strip():raise ValueError("Choose either an uploaded CV or pasted profile, not both.")
        profile,links=extract_cv(upload["name"],data,raw=True)
    if len(profile)>MAX_TEXT:raise ValueError("Profile exceeds 50,000 characters.")
    contacts=parse_cv_contacts(profile,links) if include_contacts else None
    profile=clean_text(profile)
    if not profile:raise ValueError("Enter or upload a readable CV.")
    field=payload.get("field","")
    if not isinstance(field,str) or field not in DOMAINS:raise ValueError("Choose a supported career field.")
    countries=payload.get("countries")
    if not isinstance(countries,list) or not countries or any(not isinstance(c,str) or c not in COUNTRIES for c in countries):
        raise ValueError("Choose at least one supported country.")
    def flag(key,default):
        v=payload.get(key,default)
        if not isinstance(v,bool):raise ValueError("Invalid search option.")
        return v
    k=payload.get("top_k",5)
    if type(k) is not int or not 1<=k<=20:raise ValueError("Choose 1–20 results.")
    age=payload.get("max_posted_age_days")
    if age is not None and (type(age) is not int or not 1<=age<=365):
        raise ValueError("Choose a valid posting age.")
    keywords=payload.get("keywords","")
    if not isinstance(keywords,str) or len(keywords)>200:
        raise ValueError("Keywords must be at most 200 characters.")
    keywords=tuple(dict.fromkeys(k.strip() for k in keywords.split(",") if k.strip()))
    if len(keywords)>10:raise ValueError("Enter up to 10 comma-separated title keywords.")
    if "Worldwide" in countries:countries=["Worldwide"]
    result=(CareerRequest(profile,field,tuple(dict.fromkeys(countries)),
                         flag("entry_level",True),flag("include_remote",True),
                         flag("include_uncertain",False),k,age,flag("include_unknown_age",False),keywords),flag("refresh",False))
    return (*result,contacts) if include_contacts else result

def public_report(result):
    """Exclude raw ad descriptions, complete CVs and hidden request data."""
    keys=("job_id","title","company","location","source","job_url","similarity","fit_label",
          "posted_age_days","posted_at","snapshot_fetched_at","listing_status","location_status",
          "entry_level_signal","entry_level_basis","target_field_signal")
    return {**{k:result[k] for k in ("target_field","countries","career_evidence","occupational_skill_review","next_actions","warnings","trace","job_pool_count","search_summary","sources") if k in result},
            "direct_jobs":[{k:j.get(k) for k in keys} for j in result["direct_jobs"]],
            "alternative_jobs":[{k:j.get(k) for k in keys} for j in result["alternative_jobs"]]}
