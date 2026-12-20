import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from src.rag_engine import CareerRetriever, build_chunks, load_records

class FakeEncoder:
    """Deterministic token features; tests mechanics, not semantic quality."""
    def __init__(self):
        self.calls = 0
    def encode(self, texts, **kwargs):
        self.calls += 1
        return np.asarray([[1.0, 5.0*("robot" in x.lower()), 5.0*("account" in x.lower())] for x in texts])

class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.kb=self.root/"knowledge.jsonl"
        self.cache=self.root/"index"
        docs=[
            {"id":"1","document_id":"a","title":"Robotics engineer",
             "source":"ESCO v1.2.1","source_url":"https://example.invalid/robot",
             "description":"robot design and control", "essential_skills":["robot integration","control systems"]},
            {"id":"2","document_id":"b","title":"Accountant",
             "source":"O*NET 31.1","source_url":"https://example.invalid/account",
             "description":"account reconciliation","software_skills":["account software"]},
        ]
        self.kb.write_text("\n".join(json.dumps(r) for r in docs),encoding="utf-8")
    def tearDown(self):
        self.tmp.cleanup()
    def retriever(self):
        return CareerRetriever(self.kb,self.cache,model_name="fixture",encoder=FakeEncoder())
    def test_chunks_preserve_citation(self):
        chunks=build_chunks(load_records(self.kb))
        self.assertEqual(len(chunks),4)
        self.assertTrue(all(r["source_url"] and r["chunk_id"] for r in chunks))
    def test_retrieval_and_diversity(self):
        a=self.retriever()
        summary=a.prepare()
        self.assertEqual(summary["occupations"],2)
        self.assertEqual(summary["embedding_dimension"],3)
        hits=a.retrieve("robot",k=4,max_per_occupation=1)
        self.assertEqual(hits[0]["title"],"Robotics engineer")
        self.assertEqual(len(hits),2)
        self.assertEqual(len({r["document_id"] for r in hits}),2)
        self.assertEqual(a.retrieve("robot",source="O*NET")[0]["title"],"Accountant")
    def test_cache_and_rebuild(self):
        a=self.retriever()
        self.assertFalse(a.prepare()["cached"])
        b=self.retriever()
        self.assertTrue(b.prepare()["cached"])
        self.assertEqual(b.encoder.calls,0)
        self.kb.write_text(self.kb.read_text()+"\n",encoding="utf-8")
        self.assertFalse(self.retriever().prepare()["cached"])
    def test_empty_query(self):
        a=self.retriever();a.prepare()
        with self.assertRaises(ValueError):a.retrieve("")
if __name__=="__main__":
    unittest.main()
