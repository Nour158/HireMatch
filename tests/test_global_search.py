"""Offline fixtures; no credentials, employer contact or external network calls."""
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse, parse_qs
from unittest.mock import patch
from src.job_api import JobRepository, normalize_job
from src.person3_agent import CareerAgent, CareerRequest, location_status
from src.person3_app_utils import parse_payload, public_report

NOW=datetime.now(timezone.utc)
def raw(title,location="Berlin",days=1,url=None):
    return {"title":title,"company":"Test","description":"Fresh graduates welcome. Python, SQL.",
            "location":location,"postedAt":(NOW-timedelta(days=days)).isoformat(),
            "url":url or "https://example.org/"+title.replace(" ","-")}
def job(title,location="Berlin",days=1):
    return normalize_job(raw(title,location,days),"mena",now=NOW)
def jc(n):
    return {"id":n,"jobTitle":"Junior Data Analyst "+str(n),"companyName":"Example","jobGeo":"Worldwide",
            "jobDescription":"Python SQL","pubDate":NOW.isoformat(),"url":"https://jobicy.com/jobs/"+str(n)}
def an(n):
    return {"title":"Robotics engineer "+str(n),"company_name":"Example","location":"Berlin",
            "description":"C++ ROS","created_at":int(NOW.timestamp()-86400),"remote":False,
            "url":"https://www.arbeitnow.com/jobs/"+str(n)}
class Match:
    def rank(self,profile,jobs,k):return [{**j,"similarity":.65,"fit_label":"Potential Fit"} for j in jobs[:k]]
class Retrieve:
    def retrieve(self,query,k):return []
class Repo:
    def __init__(self,rows):self.rows=rows
    def collect(self,refresh=False):return self.rows,[]

class GlobalTests(unittest.TestCase):
    def test_worldwide(self):
        req=CareerRequest("Python","AI/Data",("Worldwide",))
        self.assertEqual(location_status(job("Data Analyst","Berlin"),req),"worldwide_destination")
        self.assertEqual(location_status(job("Data Analyst","São Paulo"),req),"worldwide_destination")
        self.assertEqual(location_status(job("Data Analyst",""),req),"uncertain")
        self.assertEqual(location_status(normalize_job(jc(1),"jobicy"),req),"global_remote")
    def test_named_geography(self):
        for country,city in [("Germany","Berlin"),("United Kingdom","London"),("United States","Seattle"),("Japan","Tokyo")]:
            req=CareerRequest("Python","AI/Data",(country,))
            self.assertEqual(location_status(job("Data Analyst",city),req),"requested_location")
            self.assertEqual(location_status(job("Data Analyst","Dubai"),req),"excluded")
    def test_remote_off(self):
        self.assertEqual(location_status(normalize_job(jc(1),"jobicy"),CareerRequest("SQL","AI/Data",("Worldwide",),include_remote=False)),"excluded")
    def test_normalize_new_providers(self):
        a=normalize_job(jc(1),"jobicy",now=NOW)
        self.assertEqual((a["source"],a["location"],a["remote"],a["posted_age_days"]),("Jobicy","Worldwide",True,0))
        b=normalize_job(an(2),"arbeitnow",now=NOW)
        self.assertEqual((b["source"],b["location"],b["remote"],b["posted_age_days"]),("Arbeitnow","Berlin",False,1))
        self.assertEqual(b["job_url"],an(2)["url"])
    def test_pagination_cooldown(self):
        calls=[]
        def fetch(url,token=None):
            self.assertIsNone(token)
            calls.append(url)
            u=urlparse(url);q=parse_qs(u.query)
            if u.netloc=="jobicy.com":
                self.assertEqual(q["count"],["100"])
                if "cursor" in q:
                    self.assertEqual(q["cursor"],["opaque/+ cursor"])
                    return {"jobs":[jc(2)],"nextCursor":None}
                return {"jobs":[jc(1)],"nextCursor":"opaque/+ cursor"}
            if q["page"]==["1"]:return {"data":[an(1)],"links":{"next":"https://ignored.example/"}}
            return {"data":[an(2)],"links":{"next":None}}
        with tempfile.TemporaryDirectory() as tmp,patch("src.job_api.time.sleep"):
            repo=JobRepository(tmp,permitted_sources=("jobicy","arbeitnow"),fetch=fetch)
            jobs,trace=repo.collect(refresh=True)
            self.assertEqual(len(jobs),4)
            self.assertEqual(len(calls),4)
            self.assertTrue(all(x["mode"]=="api_read" for x in trace))
            jobs,trace=JobRepository(tmp,permitted_sources=("jobicy","arbeitnow"),fetch=fetch).collect(refresh=True)
            self.assertEqual(len(calls),4)
            self.assertEqual(len(jobs),4)
            self.assertTrue(all(x["mode"]=="cooldown_snapshot" for x in trace))
    def test_partial_fallback(self):
        def fetch(url,token=None):
            if "cursor=" in url:raise TimeoutError("private")
            return {"jobs":[jc(1)],"nextCursor":"more"}
        with tempfile.TemporaryDirectory() as tmp,patch("src.job_api.time.sleep"):
            jobs,trace=JobRepository(tmp,permitted_sources=("jobicy",),fetch=fetch).collect(refresh=True)
            self.assertEqual(len(jobs),1)
            self.assertEqual(trace[0]["mode"],"api_read_partial")
            self.assertNotIn("private",str(trace))
    def test_freshness_keywords_and_summary(self):
        rows=[job("Junior Data Analyst"),job("Junior Data Scientist",days=70),
              job("Senior Data Analyst","London"),job("Robot Intern","Tokyo")]
        rows.append({**job("Data Analyst Intern","Cairo"),"posted_age_days":None})
        agent=CareerAgent(Repo(rows),Match(),Retrieve())
        req=CareerRequest("SQL","AI/Data",("Worldwide",),max_posted_age_days=30,keywords=("Data Analyst",))
        out=public_report(agent.run(req))
        self.assertEqual([x["title"] for x in out["direct_jobs"]],["Junior Data Analyst"])
        self.assertEqual(out["search_summary"]["location_count"],5)
        self.assertEqual(out["search_summary"]["freshness_count"],3)
        self.assertEqual(out["search_summary"]["keyword_count"],2)
        self.assertEqual(out["search_summary"]["direct_candidates"],1)
        self.assertNotIn("job_text",out["direct_jobs"][0])
        req=CareerRequest("SQL","Any field",("Worldwide",),entry_level=False,max_posted_age_days=30,include_unknown_age=True)
        self.assertEqual(len(agent.run(req)["direct_jobs"]),4)
    def test_payload(self):
        req,refresh=parse_payload({"profile":"Python","field":"Any field","countries":["Worldwide","Egypt"],"top_k":20,"max_posted_age_days":30,"keywords":"ROS, embedded","refresh":True})
        self.assertEqual(req.countries,("Worldwide",))
        self.assertEqual(req.keywords,("ROS","embedded"))
        self.assertEqual(req.top_k,20)
        self.assertTrue(refresh)
        with self.assertRaises(ValueError):
            parse_payload({"profile":"Python","field":"AI/Data","countries":["Worldwide"],"max_posted_age_days":-2})
if __name__=="__main__":unittest.main()
