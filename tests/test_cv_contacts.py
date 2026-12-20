import base64
import io
import unittest
from src.cv_contacts import parse_cv_contacts
from src.person3_app_utils import parse_payload
from src.application_agent import ApplicationSession

SAMPLE="""MONA HASSAN
Artificial Intelligence Engineer
Cairo, Egypt | +20 100 123 4567 | mona@example.org
linkedin.com/in/mona-hassan | github.com/monahassan
PROFESSIONAL SUMMARY
Machine learning graduate with Python, SQL and statistics coursework.
EDUCATION
Bachelor of Engineering
"""
class Tests(unittest.TestCase):
    def test_header_extraction(self):
        r=parse_cv_contacts(SAMPLE)
        f=r["fields"]
        self.assertEqual(f["full_name"],"MONA HASSAN")
        self.assertEqual(f["first_name"],"MONA")
        self.assertEqual(f["last_name"],"HASSAN")
        self.assertEqual(f["email"],"mona@example.org")
        self.assertEqual(f["phone"],"+20 100 123 4567")
        self.assertEqual(f["linkedin"],"https://linkedin.com/in/mona-hassan")
        self.assertEqual(f["portfolio"],"https://github.com/monahassan")
        self.assertIn("Machine learning graduate",r["background"])
        self.assertNotIn("mona@example.org",r["background"])
    def test_ambiguous_contacts(self):
        r=parse_cv_contacts("Mona Ahmed Hassan\nfirst@example.org second@example.org\nProfessional summary\nPython SQL")
        self.assertEqual(r["fields"]["full_name"],"Mona Ahmed Hassan")
        self.assertEqual(r["fields"]["first_name"],"")
        self.assertEqual(r["fields"]["last_name"],"")
        self.assertEqual(r["fields"]["email"],"")
    def test_no_guess(self):
        r=parse_cv_contacts("Fictional final-year AI student. Python SQL.")
        self.assertEqual(r["detected_fields"],[])
    def test_embedded_pdf_links(self):
        r=parse_cv_contacts("MONA HASSAN\nAI Engineer\nProfessional summary\nPython",["mailto:mona@example.org","tel:+201001234567","https://linkedin.com/in/mona-hassan"])
        self.assertEqual(r["fields"]["email"],"mona@example.org")
        self.assertEqual(r["fields"]["phone"],"+201001234567")
        self.assertEqual(r["fields"]["linkedin"],"https://linkedin.com/in/mona-hassan")
    def test_parse_uploaded_and_draft(self):
        payload={"profile":"","field":"AI/Data","countries":["Egypt"],"upload":{"name":"cv.txt","data":base64.b64encode(SAMPLE.encode()).decode()}}
        request,refresh,contacts=parse_payload(payload,include_contacts=True)
        self.assertNotIn("mona@example.org",request.profile)
        session=ApplicationSession()
        job={"job_id":"fixture","title":"Junior AI Engineer","company":"Example","job_url":"https://example.org/apply"}
        key=session.set_analysis({"direct_jobs":[job],"alternative_jobs":[]},request.profile,contacts)
        draft=session.prepare(key,"fixture")
        self.assertEqual(draft["fields"]["email"],"mona@example.org")
        self.assertIn("Machine learning graduate",draft["fields"]["cover_letter"])
        self.assertNotIn("mona@example.org",draft["fields"]["cover_letter"])
        self.assertEqual(len(draft["autofilled_fields"]),7)
    def test_docx_text(self):
        try:from docx import Document
        except ImportError:self.skipTest("python-docx unavailable")
        d=Document()
        for line in SAMPLE.splitlines():d.add_paragraph(line)
        buffer=io.BytesIO();d.save(buffer)
        _,_,contacts=parse_payload({"field":"AI/Data","countries":["Egypt"],"upload":{"name":"cv.docx","data":base64.b64encode(buffer.getvalue()).decode()}},include_contacts=True)
        self.assertEqual(contacts["fields"]["email"],"mona@example.org")
    def test_pdf_text(self):
        try:from reportlab.pdfgen import canvas
        except ImportError:self.skipTest("reportlab unavailable")
        buf=io.BytesIO();c=canvas.Canvas(buf);y=770
        for line in SAMPLE.splitlines():
            c.drawString(35,y,line);y-=20
        c.save()
        _,_,contacts=parse_payload({"field":"AI/Data","countries":["Egypt"],"upload":{"name":"cv.pdf","data":base64.b64encode(buf.getvalue()).decode()}},include_contacts=True)
        self.assertEqual(contacts["fields"]["full_name"],"MONA HASSAN")
        self.assertEqual(contacts["fields"]["email"],"mona@example.org")

if __name__=="__main__":unittest.main()
