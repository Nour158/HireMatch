"""Integration adapter for Person 2's saved SBERT, without refitting."""
from pathlib import Path
import json
import re
import html
import unicodedata
import numpy as np
from src.rag_engine import _unit

LABELS = ["No Fit", "Potential Fit", "Good Fit"]

def clean_text(value):
    """Match the existing training notebook's text normalization."""
    text=unicodedata.normalize("NFKC",html.unescape(str(value or "")))
    text=re.sub(r"<(?:script|style)\b[^>]*>.*?</(?:script|style)>"," ",text,flags=re.I|re.S)
    text=re.sub(r"</?[A-Za-z][^>]*>"," ",text)
    text=re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}"," ",text)
    text=re.sub(r"https?://\S+|www\.\S+"," ",text,flags=re.I)
    text=re.sub(r"(?<!\w)(?:\+?\d[\d() .-]{7,}\d)(?!\w)"," ",text)
    return re.sub(r"\s+"," ",text).strip()

class FrozenJobMatcher:
    """Score job texts locally with the exact validation-calibrated thresholds.

    Scores measure semantic relevance; they are not hiring probabilities or
    eligibility decisions. Inputs are truncated by the original encoder.
    """
    def __init__(self, root, device=None, batch_size=8, *, encoder=None):
        root=Path(root)
        self.path=root/"models"/"hirematch_sbert_final"
        p=root/"models"/"sbert_finetuned_thresholds.json"
        values=json.loads(p.read_text(encoding="utf-8"))["thresholds"]
        self.low,self.high=map(float,values)
        if not -1<=self.low<self.high<=1:raise ValueError("Invalid saved score thresholds")
        if encoder is None:
            if not (self.path/"model.safetensors").is_file():
                raise FileNotFoundError("Person 2 fine-tuned model artifact missing")
            from sentence_transformers import SentenceTransformer
            encoder=SentenceTransformer(str(self.path),device=device,local_files_only=True)
        self.encoder=encoder
        self.batch_size=int(batch_size)

    def rank(self, resume_text, jobs, k=10):
        if k<1:raise ValueError("k must be positive")
        cv=clean_text(resume_text)
        if not cv:raise ValueError("Empty resume")
        cleaned=[(j,clean_text(j.get("job_text") or j.get("description") or "")) for j in jobs]
        cleaned=[(j,t) for j,t in cleaned if t]
        if not cleaned:return []
        unique=list(dict.fromkeys([cv]+[t for _,t in cleaned]))
        embeddings=_unit(self.encoder.encode(unique,batch_size=self.batch_size,convert_to_numpy=True,
                                             normalize_embeddings=True,show_progress_bar=False))
        lookup={s:i for i,s in enumerate(unique)}
        out=[]
        for j,t in cleaned:
            score=float(np.clip(embeddings[lookup[cv]]@embeddings[lookup[t]],-1,1))
            label=LABELS[0 if score<self.low else 1 if score<self.high else 2]
            out.append({**j,"similarity":score,"fit_label":label})
        return sorted(out,key=lambda r:-r["similarity"])[:k]
