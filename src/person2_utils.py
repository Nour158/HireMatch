# HireMatch Person 2 data and inference helpers.
from pathlib import Path
import unicodedata, html, re, hashlib
import pandas as pd
import numpy as np

def clean_text(value):
    if value is None or pd.isna(value): return ""
    text = unicodedata.normalize("NFKC", html.unescape(str(value)))
    text = re.sub(r"<(?:script|style)\b[^>]*>.*?</(?:script|style)>", " ", text, flags=re.I|re.S)
    text = re.sub(r"</?[A-Za-z][^>]*>", " ", text)
    text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", " ", text)
    text = re.sub(r"https?://\S+|www\.\S+", " ", text, flags=re.I)
    text = re.sub(r"(?<!\w)(?:\+?\d[\d() .-]{7,}\d)(?!\w)", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def stable_id(text, prefix):
    normalized = re.sub(r"\s+", " ", str(text)).strip().casefold()
    return prefix + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def parse_cv(path):
    path=Path(path); ext=path.suffix.lower()
    if ext==".pdf":
        from pypdf import PdfReader
        text="\n".join(p.extract_text() or "" for p in PdfReader(str(path)).pages)
    elif ext==".docx":
        from docx import Document
        doc=Document(str(path))
        text="\n".join([p.text for p in doc.paragraphs]+[
            " | ".join(c.text for c in row.cells) for table in doc.tables for row in table.rows])
    elif ext==".txt":
        text=path.read_text(encoding="utf-8-sig")
    else: raise ValueError("Use PDF, DOCX or TXT.")
    text=clean_text(text)
    if not text: raise ValueError("No extractable text. Scanned CVs may require OCR.")
    return text


def normalized_skill(s):
    s=unicodedata.normalize("NFKC",str(s)).casefold()
    s=re.sub(r"[\u064b-\u065f\u0670\u0640]","",s)
    return re.sub(r"\s+"," ",s).strip()


def extract_skills(text, aliases):
    text=normalized_skill(text)
    matched=[]
    for canonical,variants in aliases.items():
        if any(re.search(r"(?<![\w+#])"+re.escape(normalized_skill(v))+r"(?![\w+#])",text) for v in variants if str(v).strip()):
            matched.append(canonical)
    return sorted(set(matched))


def skill_gap(resume_skills,job_skills):
    a,b=set(resume_skills),set(job_skills)
    return {"matched_skills":sorted(a&b),"missing_skills":sorted(b-a),
            "additional_skills":sorted(a-b),"skill_coverage":len(a&b)/len(b) if b else None}


def classify_scores(scores, thresholds):
    t1,t2 = thresholds
    return np.where(np.asarray(scores)<t1,0,np.where(np.asarray(scores)<t2,1,2))
