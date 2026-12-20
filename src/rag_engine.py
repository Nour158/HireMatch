"""Source-attributed career retrieval for HireMatch.

The index uses a general-purpose sentence encoder (separate from the trained
resume/job matcher), exact cosine retrieval and bounded occupation diversity.
No job or CV text is transmitted to a third-party service.
"""
from __future__ import annotations
import hashlib
import json
import re
import time
from pathlib import Path

import numpy as np

DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
INDEX_SCHEMA = 1

def _string(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()

def _sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def _word_chunks(text, size=85, overlap=12):
    words = _string(text).split()
    start = 0
    while start < len(words):
        yield " ".join(words[start:start+size])
        if start+size >= len(words):
            break
        start += size-overlap

def _skill_chunks(values, words=78):
    """Prefer whole skill phrases, splitting oversized individual phrases."""
    batch, count = [], 0
    for raw in values or []:
        for label in _word_chunks(raw, words, 0):
            n = len(label.split())
            if batch and count+n > words:
                yield "; ".join(batch)
                batch, count = [], 0
            batch.append(label)
            count += n
    if batch:
        yield "; ".join(batch)

def load_records(path):
    records = []
    seen = set()
    with Path(path).open(encoding="utf-8-sig") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            r = json.loads(line)
            key = r.get("document_id") or f"{r.get('source')}::{r.get('id')}"
            if key in seen:
                raise ValueError(f"Duplicate knowledge document ID at line {line_no}")
            if not all(r.get(x) for x in ("source", "id", "title", "source_url")):
                raise ValueError(f"Incomplete knowledge record at line {line_no}")
            seen.add(key)
            records.append({**r, "document_id": key})
    if not records:
        raise ValueError("Career knowledge file is empty; run Notebook 05.")
    return records

def build_chunks(records):
    result = []
    for r in records:
        pieces = []
        for block in _word_chunks(r.get("description", "")):
            pieces.append(("occupation_description", block))
        if str(r["source"]).startswith("ESCO"):
            groups = [
                ("essential_skills", r.get("essential_skills", [])),
                ("optional_skills", r.get("optional_skills", [])),
                ("other_linked_skills", r.get("unclassified_skills", [])),
            ]
        else:
            groups = [
                ("high_importance_skills", r.get("essential_skills", [])),
                ("workplace_software", r.get("software_skills", [])),
            ]
        if not any(x[1] for x in groups):
            groups.append(("associated_skills", r.get("skills", [])))
        for section, values in groups:
            for text in _skill_chunks(values):
                pieces.append((section, text))
        if not pieces:
            pieces = [("occupation_title", r["title"])]
        for i, (section, text) in enumerate(pieces):
            result.append({
                "chunk_id": f"{r['document_id']}:{i}",
                "document_id": r["document_id"],
                "source": r["source"],
                "source_id": r["id"],
                "source_url": r["source_url"],
                "title": r["title"],
                "section": section,
                "text": f"Occupation: {r['title']}. {section.replace('_',' ')}: {text}",
                "evidence": text,
            })
    return result

def _unit(v):
    v = np.asarray(v, dtype=np.float32)
    if v.ndim != 2 or not np.isfinite(v).all():
        raise ValueError("Expected a finite 2D embedding matrix")
    n = np.linalg.norm(v, axis=1, keepdims=True)
    if np.any(n <= 1e-12):
        raise ValueError("Encountered zero-norm embedding")
    return v / n

class CareerRetriever:
    """Load or build a reproducible local occupation index.

    Optional encoder injection makes the retrieval logic testable without
    downloading a model. The cache represents the supplied knowledge file and
    named encoder; delete/rebuild it if the encoder weights are replaced.
    """
    def __init__(self, knowledge_path, cache_dir, model_name=DEFAULT_MODEL,
                 *, encoder=None, device=None, batch_size=16,
                 local_files_only=True):
        self.knowledge_path = Path(knowledge_path)
        self.cache_dir = Path(cache_dir)
        self.model_name = str(model_name)
        self.batch_size = int(batch_size)
        if self.batch_size < 1:
            raise ValueError("batch_size must be positive")
        self.records = load_records(self.knowledge_path)
        self.chunks = build_chunks(self.records)
        if encoder is None:
            from sentence_transformers import SentenceTransformer
            encoder = SentenceTransformer(self.model_name, device=device,
                                          local_files_only=local_files_only)
        self.encoder = encoder
        self.fingerprint = {
            "schema": INDEX_SCHEMA,
            "knowledge_sha256": _sha256(self.knowledge_path),
            "model": self.model_name,
            "num_chunks": len(self.chunks),
        }
        self.index = None

    def _encode(self, texts):
        arr = self.encoder.encode(
            texts, batch_size=self.batch_size, convert_to_numpy=True,
            normalize_embeddings=True, show_progress_bar=False
        )
        return _unit(arr)

    def prepare(self, force=False):
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        meta = self.cache_dir / "manifest.json"
        matrix = self.cache_dir / "embeddings.npy"
        start = time.perf_counter()
        loaded = False
        if not force and meta.exists() and matrix.exists():
            try:
                manifest = json.loads(meta.read_text(encoding="utf-8"))
                if (manifest.get("fingerprint") == self.fingerprint
                    and manifest.get("matrix_sha256") == _sha256(matrix)):
                    a = np.load(matrix, allow_pickle=False)
                    if a.ndim == 2 and len(a) == len(self.chunks) and np.isfinite(a).all():
                        self.index = _unit(a)
                        loaded = True
            except (OSError, ValueError, KeyError):
                loaded = False
        if not loaded:
            self.index = self._encode([r["text"] for r in self.chunks])
            if len(self.index) != len(self.chunks):
                raise ValueError("Encoded chunk count mismatch")
            tmp = self.cache_dir / "embeddings.tmp"
            with tmp.open("wb") as f:
                np.save(f, self.index, allow_pickle=False)
            tmp.replace(matrix)
            temp_meta = self.cache_dir / "manifest.tmp"
            temp_meta.write_text(json.dumps({
                "fingerprint": self.fingerprint,
                "matrix_sha256": _sha256(matrix),
                "dimensions": int(self.index.shape[1])
            }, indent=2), encoding="utf-8")
            temp_meta.replace(meta)
        return {
            "occupations": len(self.records), "chunks": len(self.chunks),
            "embedding_dimension": int(self.index.shape[1]), "cached": loaded,
            "seconds": round(time.perf_counter()-start, 3),
            "model": self.model_name, "method": "normalized cosine / exact vector search",
        }

    def retrieve(self, query, k=5, max_per_occupation=1, source=None):
        if self.index is None:
            raise RuntimeError("Call prepare() before retrieve().")
        query = _string(query)
        if not query:
            raise ValueError("Query is empty")
        if k < 1 or max_per_occupation < 1:
            raise ValueError("k and max_per_occupation must be positive")
        vector = self._encode([query])[0]
        if self.index.shape[1] != len(vector):
            raise ValueError("Encoder size differs from index; rebuild it.")
        scores = self.index @ vector
        order = np.argsort(-scores, kind="stable")
        chosen, used = [], {}
        for ix in order:
            hit = self.chunks[int(ix)]
            if source and not hit["source"].startswith(source):
                continue
            doc = hit["document_id"]
            if used.get(doc, 0) >= max_per_occupation:
                continue
            used[doc] = used.get(doc, 0)+1
            chosen.append({**hit, "score": float(np.clip(scores[ix],-1,1))})
            if len(chosen) >= k:
                break
        return chosen

    def occupation(self, document_id):
        return next((r for r in self.records if r["document_id"] == document_id), None)
