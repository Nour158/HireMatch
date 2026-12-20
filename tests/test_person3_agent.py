import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.job_api import JobRepository, normalize_job, deduplicate
from src.person3_agent import CareerAgent, CareerRequest, location_status

def job(title, location="Cairo", source="mena", **extra):
    return normalize_job({"title":title,"description":"Python SQL data analysis and reporting.",
            "company":"Example","location":location,"url":"https://example.org/"+title.replace(" ","-"),**extra},source)

class Matcher:
    def rank(self, profile, jobs,k):
        return [{**j,"similarity":.7,"fit_label":"Potential Fit"} for j in jobs[:k]]

class Retriever:
    def retrieve(self, query,k):
        return [{"section":"essential_skills","title":"Data analyst","source_url":"https://example.org/occupation",
                 "evidence":"Python; SQL; data visualization","score":.8}]

class Repo:
    def __init__(self,jobs):self.jobs=jobs
    def collect(self,refresh=False):return self.jobs,[{"source":"fixture","mode":"local_snapshot"}]

class Tests(unittest.TestCase):
    def test_normalization_keeps_source_and_url(self):
        r=job("Junior Data Analyst",source="remotive")
        self.assertEqual(r["source"],"Remotive")
        self.assertEqual(r["listing_status"],"unverified_snapshot")
        self.assertTrue(r["job_url"].startswith("https://"))
    def test_invalid_link_is_rejected(self):
        self.assertIsNone(job("Analyst",url="javascript:alert(1)"))
    def test_dedup(self):
        j=job("Junior Data Analyst")
        self.assertEqual(len(deduplicate([j,j])),1)
    def test_geography(self):
        request=CareerRequest("Python","AI/Data")
        self.assertEqual(location_status(job("Data Analyst","Cairo"),request),"requested_location")
        self.assertEqual(location_status(job("Data Analyst","Dubai"),request),"excluded")
        self.assertEqual(location_status(job("Data Analyst","EMEA"),request),"uncertain")
        self.assertEqual(location_status(job("Data Analyst","Worldwide",source="remotive"),request),"global_remote")
    def test_snapshot_and_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/"data/live_jobs/mena"
            d.mkdir(parents=True)
            row={"title":"Junior Data Analyst","description":"SQL","company":"Example","location":"Cairo","url":"https://example.org/job"}
            (d/"mena_api_verified.json").write_text(json.dumps([row]))
            def fail(*a,**k):raise TimeoutError("secret")
            repo=JobRepository(tmp,permitted_sources=("mena",),fetch=fail)
            with patch.dict("os.environ",{"APIFY_API_TOKEN":"test-token"}):
                jobs,trace=repo.collect(refresh=True)
            self.assertEqual(len(jobs),1)
            self.assertEqual(trace[0]["mode"],"fallback_snapshot")
            self.assertNotIn("secret",str(trace))
    def test_read_only_api_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls=[]
            def fetch(url,token=None):
                calls.append((url,token))
                return [{"title":"Junior Data Analyst","description":"SQL","company":"Example","location":"Cairo","url":"https://example.org/job"}]
            repo=JobRepository(tmp,permitted_sources=("mena",),fetch=fetch)
            with patch.dict("os.environ",{"APIFY_API_TOKEN":"test-token"}):
                jobs,trace=repo.collect(refresh=True)
            self.assertEqual(len(jobs),1)
            self.assertIn("/runs/last/dataset/items",calls[0][0])
            self.assertEqual(calls[0][1],"test-token")
            self.assertEqual(trace[0]["mode"],"api_read")
            self.assertEqual(len(repo.collect()[0]),1)
            self.assertEqual(len(calls),1)
    def test_direct_and_alternative(self):
        rows=[job("Junior Data Analyst"),job("Data Analyst Director"),job("Robotics Intern","Dubai"),job("Operations Intern")]
        out=CareerAgent(Repo(rows),Matcher(),Retriever()).run(CareerRequest("Python SQL","AI/Data"))
        self.assertEqual([r["title"] for r in out["direct_jobs"]],["Junior Data Analyst"])
        self.assertEqual([r["title"] for r in out["alternative_jobs"]],["Operations Intern"])
        self.assertIn("planner",[r["tool"] for r in out["trace"]])
        self.assertEqual([r["found_in_profile"] for r in out["occupational_skill_review"]],[True,True,False])
    def test_no_results_still_has_evidence(self):
        out=CareerAgent(Repo([]),Matcher(),Retriever()).run(CareerRequest("ROS","Robotics/Automation"))
        self.assertFalse(out["direct_jobs"])
        self.assertTrue(out["career_evidence"])
        self.assertTrue(any("No direct" in w for w in out["warnings"]))
    def test_unknown_location_opt_in(self):
        a=CareerAgent(Repo([job("Data Analyst Intern","EMEA")]),Matcher(),Retriever())
        self.assertFalse(a.run(CareerRequest("SQL","AI/Data"))["direct_jobs"])
        self.assertEqual(len(a.run(CareerRequest("SQL","AI/Data",include_uncertain=True))["direct_jobs"]),1)
    def test_validation(self):
        with self.assertRaises(ValueError):
            CareerAgent(Repo([]),Matcher(),Retriever()).run(CareerRequest("","AI/Data"))

if __name__=="__main__":unittest.main()
