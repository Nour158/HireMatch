import tempfile
import unittest
import json
from pathlib import Path
import numpy as np
from src.person3_models import FrozenJobMatcher

class FakeEncoder:
    def encode(self,texts,**kwargs):
        return np.asarray([[1,0] if "python" in x.lower() else [0,1] for x in texts],dtype=float)

class MatcherTests(unittest.TestCase):
    def test_saved_thresholds_and_ranking(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"models").mkdir()
            (root/"models/sbert_finetuned_thresholds.json").write_text(json.dumps({"thresholds":[.2,.8]}))
            m=FrozenJobMatcher(root,encoder=FakeEncoder())
            hits=m.rank("python", [{"title":"Accounting","job_text":"ledger"},{"title":"Data scientist","job_text":"Python"}])
            self.assertEqual(hits[0]["title"],"Data scientist")
            self.assertEqual(hits[0]["fit_label"],"Good Fit")
            self.assertEqual(hits[1]["fit_label"],"No Fit")
    def test_invalid_thresholds(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"models").mkdir()
            (root/"models/sbert_finetuned_thresholds.json").write_text(json.dumps({"thresholds":[.8,.2]}))
            with self.assertRaises(ValueError):
                FrozenJobMatcher(root,encoder=FakeEncoder())
if __name__=="__main__":unittest.main()
