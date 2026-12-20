import unittest
from src.form_agent import propose_questions, validate_answers, classify, fill_scanned
from src.application_agent import revision
from src.cv_contacts import parse_cv_contacts

def row(i,label,kind="text",**extra):
    return {**dict(index=i,label=label,type=kind,visible=True,enabled=True,empty=True,required=True,options=[],name="",autocomplete=""),**extra}

class FakeLoc:
    def __init__(self,page,index=None):self.page=page;self.index=index
    def evaluate_all(self,js):return self.page.rows
    def nth(self,i):return FakeLoc(self.page,i)
    def is_visible(self):return True
    def is_enabled(self):return True
    def is_editable(self):return True
    def input_value(self,timeout=None):return self.page.values.get(self.index,"")
    def fill(self,value,timeout=None):self.page.values[self.index]=value;self.page.rows[self.index]["empty"]=False
    def select_option(self,label,timeout=None):self.fill(label)
class FakePage:
    url="https://example.org/apply"
    def __init__(self,rows):self.rows=rows;self.values={}
    def locator(self,s):return FakeLoc(self)

class Test(unittest.TestCase):
    def test_fact_mapping(self):
        rows=[row(0,"First name"),row(1,"University"),row(2,"Graduation year","number"),row(3,"Years of experience","number"),row(4,"Technical skills","textarea")]
        q=propose_questions(rows,{"first_name":"Alex","university":"Fictional University","graduation_year":"2026","skills":"Python, SQL"})
        self.assertEqual([x["answer"] for x in q],["Alex","Fictional University","2026","","Python, SQL"])
    def test_manual_questions(self):
        for label in ["Do you require visa sponsorship?","Date of birth","Gender","Salary expectations","I agree to the privacy policy","Password","Nationality","Do you have a valid work authorization?"]:
            self.assertIsNone(classify(label))
        q=propose_questions([row(0,"Name",autocomplete="cc-name")],{"full_name":"Alex"})
        self.assertFalse(q[0]["supported"])
    def test_dropdown_exact_only(self):
        r=row(0,"Highest level of education","select")
        r["options"]=[{"label":"Bachelor's","value":"b"},{"label":"Master's","value":"m"}]
        q=propose_questions([r],{"degree":"Bachelor's"})
        self.assertEqual(q[0]["answer"],"Bachelor's")
        self.assertEqual(propose_questions([r],{"degree":"BSc"})[0]["answer"],"")
        with self.assertRaises(ValueError):validate_answers({q[0]["id"]:"Doctorate"},q)
    def test_unprovided_facts_not_invented(self):
        q=propose_questions([row(0,"Years of experience","number"),row(1,"Why are you interested in this role?","textarea")],{"profile_summary":"Python coursework."})
        self.assertEqual(q[0]["answer"],"")
        self.assertIn("Python coursework.",q[1]["answer"])
    def test_scan_fill_actual_control_mapping(self):
        p=FakePage([row(0,"University"),row(1,"Technical skills","textarea"),row(2,"Visa sponsorship")])
        q=propose_questions(p.rows,{"university":"Fictional University","skills":"SQL"})
        a={q[0]["id"]:q[0]["answer"],q[1]["id"]:"SQL and Python"}
        out=fill_scanned(p,revision(p.url),q,a)
        self.assertEqual(p.values,{0:"Fictional University",1:"SQL and Python"})
        self.assertEqual(len(out["filled"]),2);self.assertFalse(out["submitted"])
    def test_reject_unapproved_fields(self):
        q=propose_questions([row(0,"Nationality")],{"nationality":"Unknown"})
        with self.assertRaises(ValueError):validate_answers({q[0]["id"]:"Unknown"},q)
    def test_form_changed(self):
        p=FakePage([row(0,"University")])
        q=propose_questions(p.rows,{"university":"Fictional University"})
        p.rows[0]["label"]="Password"
        out=fill_scanned(p,revision(p.url),q,{q[0]["id"]:"Fictional University"})
        self.assertFalse(out["filled"])
    def test_profile_facts(self):
        d=parse_cv_contacts("MONA HASSAN\nDegree: Bachelor of Science\nUniversity: Fictional University\nYears of experience: 0\nTechnical skills: Python, SQL")
        self.assertEqual(d["facts"]["degree"],"Bachelor of Science")
        self.assertEqual(d["facts"]["years_experience"],"0")
        self.assertIn("Python",d["facts"]["skills"])
if __name__=="__main__":unittest.main()
