import base64
import unittest
from src.application_agent import ApplicationSession, draft_for, validated_fields, validated_attachment, public_https, revision
from src.application_browser import fill_visible

class FakeLocator:
    def __init__(self,count=1,value="",visible=True):
        self.n=count;self.value=value;self.visible=visible;self.attachment=None
    def and_(self,other):return self
    def count(self):return self.n
    def is_visible(self):return self.visible
    def is_editable(self):return True
    def is_enabled(self):return True
    def input_value(self,timeout=None):return self.value
    def fill(self,value,timeout=None):self.value=value
    def evaluate(self,expression):return 0
    def set_input_files(self,value,timeout=None):self.attachment=value

class FakePage:
    def __init__(self,url="https://example.org/apply"):
        self.url=url
        self.controls={"First name":FakeLocator(),"Email":FakeLocator(value="existing@example.org"),
                       "Phone":FakeLocator(count=2),"Cover letter":FakeLocator(),"Resume":FakeLocator()}
    def get_by_label(self,pattern):
        matches=[v for k,v in self.controls.items() if pattern.search(k)]
        return matches[0] if len(matches)==1 else FakeLocator(count=0)
    def locator(self,selector):return object()

class Tests(unittest.TestCase):
    def fixture(self):
        session=ApplicationSession()
        job={"job_id":"j","title":"Junior Analyst","company":"Example","job_url":"https://example.org/apply"}
        context=session.set_analysis({"direct_jobs":[job],"alternative_jobs":[]},"Python SQL coursework")
        return session,context
    def test_draft_no_invention(self):
        fields=draft_for({"title":"Data Analyst","company":"Example"},"Python SQL coursework")
        self.assertIn("Python SQL coursework",fields["cover_letter"])
        self.assertEqual(fields["email"],"")
        self.assertEqual(fields["first_name"],"")
    def test_approval_required(self):
        s,c=self.fixture()
        with self.assertRaises(ValueError):s.approve(c,"j")
        s.prepare(c,"j")
        with self.assertRaises(ValueError):s.check_fill(c,"j")
        self.assertEqual(s.approve(c,"j"),"https://example.org/apply")
        s.check_fill(c,"j")
    def test_decline_blocks_fill(self):
        s,c=self.fixture()
        s.prepare(c,"j");s.decline(c,"j")
        with self.assertRaises(ValueError):s.approve(c,"j")
        with self.assertRaises(ValueError):s.check_fill(c,"j")
    def test_unlisted_job_blocked(self):
        s,c=self.fixture()
        with self.assertRaises(ValueError):s.prepare(c,"other")
    def test_public_destination(self):
        self.assertTrue(public_https("https://jobs.example.org/apply"))
        for url in ("http://jobs.example.org","https://localhost","https://127.0.0.1","https://user:pass@jobs.example.org","file:///etc/passwd"):
            self.assertFalse(public_https(url))
    def test_fields_review(self):
        v=validated_fields({"first_name":"Alex","last_name":"Example","email":"alex@example.org"})
        self.assertEqual(v["full_name"],"Alex Example")
        self.assertEqual(v["cover_letter"],"")
        with self.assertRaises(ValueError):validated_fields({"email":"wrong"})
    def test_attachment_validation(self):
        data=validated_attachment({"name":"cv.txt","data":base64.b64encode(b"Example CV").decode()})
        self.assertEqual(data["buffer"],b"Example CV")
        with self.assertRaises(ValueError):validated_attachment({"name":"cv.exe","data":"YWJj"})
    def test_fill_safe_empty_fields_only(self):
        page=FakePage()
        out=fill_visible(page,revision(page.url),{"first_name":"Alex","email":"new@example.org","phone":"123","cover_letter":"Review me"})
        self.assertEqual(out["filled"],["first_name","cover_letter"])
        self.assertIn("already",out["skipped"]["email"])
        self.assertIn("ambiguous",out["skipped"]["phone"])
        self.assertFalse(out["submitted"])
        self.assertEqual(page.controls["Email"].value,"existing@example.org")
    def test_redirect_requires_reapproval(self):
        page=FakePage("https://different.example.org/apply")
        with self.assertRaises(ValueError):fill_visible(page,revision("https://example.org/apply"),{"first_name":"Alex"})
    def test_demo_cannot_fill_external(self):
        page=FakePage()
        with self.assertRaises(ValueError):fill_visible(page,revision(page.url),{"first_name":"Alex"},demo_url="http://127.0.0.1:8765/application-demo")
    def test_demo_only(self):
        page=FakePage("http://127.0.0.1:8765/application-demo")
        r=fill_visible(page,revision(page.url),{"first_name":"Alex"},demo_url=page.url)
        self.assertEqual(r["filled"],["first_name"])
        self.assertFalse(r["submitted"])
    def test_resume_attachment(self):
        page=FakePage()
        file={"name":"cv.txt","mimeType":"text/plain","buffer":b"Example"}
        r=fill_visible(page,revision(page.url),{},attachment=file)
        self.assertEqual(r["filled"],["resume"])
        self.assertEqual(page.controls["Resume"].attachment,file)
        self.assertFalse(r["submitted"])
if __name__=="__main__":unittest.main()
