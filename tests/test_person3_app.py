import base64
import io
import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from src.person3_app_utils import extract_cv, parse_payload, public_report
from src.person3_agent import CareerAgent, CareerRequest
from src.job_api import normalize_job
import hirematch_app

PAYLOAD={"profile":"Python SQL","field":"AI/Data","countries":["Egypt"]}

class Tests(unittest.TestCase):
    def test_profile(self):
        req,refresh=parse_payload(PAYLOAD)
        self.assertEqual(req.profile,"Python SQL")
        self.assertFalse(refresh)
    def test_txt_upload(self):
        p={**PAYLOAD,"profile":"","upload":{"name":"cv.txt","data":base64.b64encode(b"Python\nSQL").decode()}}
        req,_=parse_payload(p)
        self.assertEqual(req.profile,"Python SQL")
    def test_upload_errors(self):
        with self.assertRaises(ValueError):extract_cv("bad.exe",b"data")
        with self.assertRaises(ValueError):extract_cv("cv.txt",b"")
        with self.assertRaises(ValueError):parse_payload({**PAYLOAD,"top_k":True})
        with self.assertRaises(ValueError):parse_payload({**PAYLOAD,"countries":["USA"]})
    def test_profile_contacts_removed(self):
        req,_=parse_payload({**PAYLOAD,"profile":"Python SQL someone@example.org"})
        self.assertNotIn("@",req.profile)
    def test_public_report(self):
        r=public_report({"profile":"private","direct_jobs":[{"title":"Analyst","description":"full text","job_text":"raw","similarity":.4}],"alternative_jobs":[]})
        self.assertNotIn("profile",r)
        self.assertNotIn("description",r["direct_jobs"][0])
        self.assertNotIn("job_text",r["direct_jobs"][0])
    def test_entry_description(self):
        def job(title):
            return normalize_job({"title":title,"description":"Fresh graduates welcome. SQL and Python.","company":"Fixture","location":"Cairo","url":"https://example.org/"+title.replace(" ","-")},"mena")
        class Repo:
            def collect(self,refresh=False):return [job("Associate Data Scientist"),job("Senior Data Analyst")],[]
        class Match:
            def rank(self,profile,jobs,k):return [{**j,"similarity":.7,"fit_label":"Potential Fit"} for j in jobs[:k]]
        class Retrieve:
            def retrieve(self,query,k):return []
        r=CareerAgent(Repo(),Match(),Retrieve()).run(CareerRequest("SQL","AI/Data"))
        self.assertEqual([x["title"] for x in r["direct_jobs"]],["Associate Data Scientist"])
        self.assertEqual(r["direct_jobs"][0]["entry_level_basis"],"description")
    def test_http_security_and_route(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),hirematch_app.Handler)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        def req(method,path,headers={},body=None):
            conn=HTTPConnection("127.0.0.1",server.server_port,timeout=4)
            try:
                conn.request(method,path,body=body,headers=headers)
                r=conn.getresponse();return r.status,r.read()
            finally:conn.close()
        try:
            self.assertEqual(req("GET","/")[0],200)
            self.assertEqual(req("GET","/api/status")[0],200)
            self.assertEqual(req("GET","/api/status",{"Host":"evil.example"})[0],403)
            headers={"Content-Type":"application/json","X-HireMatch-Local":"1"}
            self.assertEqual(req("POST","/api/analyze",{**headers,"Origin":"https://evil.example"},json.dumps(PAYLOAD))[0],403)
            with patch("hirematch_app.analyze",return_value={"ok":True}):
                self.assertEqual(req("POST","/api/analyze",headers,json.dumps(PAYLOAD))[0],200)
        finally:server.shutdown();server.server_close();t.join()

if __name__=="__main__":unittest.main()
