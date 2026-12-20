"""Read real application fields and propose grounded, reviewable answers.
No submission, no consent/declarations, no protected attributes or invented facts.
"""
from __future__ import annotations
import hashlib
import json
import re
from src.application_browser import LABELS, label_pattern, RESUME_LABEL
from src.application_agent import public_https, revision

EXTRA_FIELDS={
    "city":(150,r"city|current city|city of residence|current location|location"),
    "country":(150,r"country|country of residence|current country"),
    "degree":(200,r"degree|highest (?:level of )?education|education level|highest degree|what is your highest (?:level of )?education\??"),
    "university":(250,r"university|college|school|institution|educational institution|university name"),
    "major":(200,r"major|field of study|specialization|degree subject"),
    "graduation_year":(20,r"graduation year|year of graduation|expected graduation year|when did you graduate\??"),
    "current_title":(200,r"current (?:job |role )?title|current position|most recent job title"),
    "employer":(250,r"current employer|current company|most recent employer"),
    "years_experience":(20,r"years (?:of )?(?:professional |relevant |work )?experience|how many years of (?:relevant |professional |work )?experience do you have\??"),
    "skills":(3000,r"skills|technical skills|list your (?:relevant |technical )?skills\??|what (?:technical |relevant )?skills do you have\??"),
    "profile_summary":(3000,r"tell us about yourself[.?!]?|professional summary|profile summary|about yourself|briefly introduce yourself[.?!]?"),
    "experience":(4000,r"(?:relevant |professional |work )?experience|describe your (?:relevant |professional |work )?experience[.?!]?|tell us about your (?:relevant |professional |work )?experience[.?!]?"),
    "motivation":(3000,r"why (?:are you interested in|do you want to join|do you want to work at) (?:this (?:role|position|job|company|opportunity)|us|our company)[.?!]?|why are you applying[.?!]?|motivation|why this role[.?!]?"),
}
# Never automate these even if a question also resembles a supported fact.
MANUAL=re.compile(r"\b(?:password|passcode|captcha|otp|nationality|citizenship|visa|sponsor(?:ship)?|work authori[sz]ation|eligible to work|right to work|gender|sex|race|ethnicity|religion|disabilit\w*|veteran|birth|age|marital|salary|compensation|consent|privacy|agree|certif(?:y|ication)|declaration|criminal|reference|signature|social security|national id|passport|payment|credit card|bank|billing|tax|ssn)\b",re.I)
CONTROL_SELECTOR="input:not([type]), input[type=text], input[type=email], input[type=tel], input[type=url], input[type=number], input[type=file], input[type=radio], input[type=checkbox], textarea, select"

# Metadata only: never reads the contents of filled fields, just whether they are empty.
SCAN_JS="""els => els.map((el,i) => {
 const label=(el.getAttribute('aria-label') ||
   (el.getAttribute('aria-labelledby')||'').split(/\\s+/).filter(Boolean).map(id=>document.getElementById(id)?.textContent||'').join(' ').trim() ||
   Array.from(el.labels||[]).map(x=>x.textContent||'').join(' ').trim() || '').replace(/\\s+/g,' ').trim();
 const tag=el.tagName.toLowerCase(), type=tag==='input'?(el.type||'text'):tag;
 const visible=!!(el.getClientRects().length && el.offsetWidth && el.offsetHeight && getComputedStyle(el).visibility!=='hidden');
 const opt=tag==='select'?Array.from(el.options).filter(o=>!o.disabled&&o.value!=='').slice(0,80).map(o=>({label:o.textContent.trim().slice(0,300),value:o.value.slice(0,300)})):[];
 return {index:i,label:label.slice(0,400),type,visible,enabled:!el.disabled&&!el.readOnly,
   empty:type==='file'?!(el.files&&el.files.length):type==='checkbox'||type==='radio'?!el.checked:tag==='select'?!el.value:!String(el.value||'').trim(),
   required:!!el.required,options:opt,name:el.name||'',autocomplete:el.autocomplete||''};
})"""

def _normalized(s):
    return re.sub(r"\s+"," ",str(s or "")).strip().casefold()

def classify(label):
    if not label or MANUAL.search(label):return None
    if label_pattern(RESUME_LABEL).fullmatch(label):return "resume"
    for key,pattern in {**LABELS,**{k:p for k,(_,p) in EXTRA_FIELDS.items()}}.items():
        if label_pattern(pattern).fullmatch(label):return key
    return None

def _id(row):
    stable={k:row.get(k) for k in ("index","type","label","name","autocomplete","options")}
    return hashlib.sha256(json.dumps(stable,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:20]

def propose_questions(rows,fields):
    questions=[]
    for r in rows:
        if not r.get("visible") or not r.get("enabled") or not r.get("label"):continue
        kind=r.get("type");label=r["label"];key=classify(label)
        supported=not (MANUAL.search(label) or MANUAL.search(r.get("name") or "") or str(r.get("autocomplete") or "").startswith(("cc-","bday")) or r.get("autocomplete") in {"current-password","new-password","one-time-code"})
        supported=supported and bool(key) and kind in ("text","email","tel","url","number","textarea","select","file")
        supported=supported and (key=="resume")==(kind=="file")
        if not r.get("empty"):
            supported=False;reason="Already filled — preserved"
        elif not supported:reason="Manual review required"
        else:reason="From your supplied profile"
        answer=str(fields.get(key,"")) if supported and key!="resume" else ""
        if supported and key=="motivation" and not answer and fields.get("profile_summary"):
            # Application intent is explicit; use a neutral, grounded starter.
            answer="I am interested in this opportunity. My relevant background: "+str(fields["profile_summary"])[:700]
        options=r.get("options",[]) if kind=="select" else []
        if kind=="select" and answer:
            matches=[o["label"] for o in options if _normalized(o["label"])==_normalized(answer)]
            answer=matches[0] if len(matches)==1 else ""
        if kind=="number" and answer and not re.fullmatch(r"\d+(?:\.\d+)?",answer):answer=""
        if supported and not answer and key!="resume":reason="No matching supplied fact — enter or select manually"
        questions.append({"id":_id(r),"label":label,"key":key,"type":kind,"supported":bool(supported),
                          "answer":answer,"reason":reason,"required":bool(r.get("required")),"options":[o["label"] for o in options]})
    return questions[:120]

def page_rows(page):
    rows=page.locator(CONTROL_SELECTOR).evaluate_all(SCAN_JS)
    return [r for r in rows[:500] if isinstance(r,dict)]

def scan_form(page,expected_revision,fields,demo_url=None):
    if not page_allowed(page,expected_revision,demo_url):raise ValueError("Page changed; confirm the current page before scanning.")
    return propose_questions(page_rows(page),fields)

def page_allowed(page,expected_revision,demo_url):
    return (page.url==demo_url if demo_url else public_https(page.url)) and revision(page.url)==expected_revision

def validate_answers(answers,questions):
    if not isinstance(answers,dict) or len(answers)>120:raise ValueError("Invalid approved answers.")
    lookup={q["id"]:q for q in questions if q.get("supported")}
    out={}
    for field_id,answer in answers.items():
        q=lookup.get(field_id)
        if not q or q["type"]=="file" or not isinstance(answer,str) or len(answer)>8000:raise ValueError("Invalid or unsupported approved field.")
        answer=answer.strip()
        if not answer:continue
        if q["type"]=="select" and q["options"].count(answer)!=1:raise ValueError("Select an exact available option.")
        if q["type"]=="number" and not re.fullmatch(r"\d+(?:\.\d+)?",answer):raise ValueError("Numeric field requires a number.")
        out[field_id]=answer
    return out

def fill_scanned(page,expected_revision,approved_questions,answers,attachment=None,demo_url=None):
    if not page_allowed(page,expected_revision,demo_url):raise ValueError("Page changed; scan again.")
    answers=validate_answers(answers,approved_questions)
    # Re-read actual metadata and compare stable signatures before every action.
    filled=[];skipped={}
    targets=[q for q in approved_questions if q["id"] in answers or (q["supported"] and q["key"]=="resume" and attachment)]
    resume_targets=[q for q in targets if q["type"]=="file"]
    if len(resume_targets)>1:
        targets=[q for q in targets if q["type"]!="file"]
        skipped["resume"]="Multiple resume inputs; attach manually."
    for q in targets:
        if not page_allowed(page,expected_revision,demo_url):raise ValueError("Page changed during filling. Review the form.")
        rows=page_rows(page)
        matches=[r for r in rows if _id(r)==q["id"]]
        if len(matches)!=1:skipped[q["label"]]="Form changed; scan again";continue
        r=matches[0]
        fresh=propose_questions([r],{})
        if not fresh or not fresh[0]["supported"] or fresh[0]["key"]!=q["key"]:
            skipped[q["label"]]="No longer an empty supported field";continue
        loc=page.locator(CONTROL_SELECTOR).nth(r["index"])
        try:
            if not loc.is_visible() or not loc.is_enabled():skipped[q["label"]]="Not visible or enabled";continue
            if q["type"]=="file":
                if loc.evaluate("(el)=>el.files&&el.files.length"):skipped[q["label"]]="Already has a file";continue
                loc.set_input_files(attachment,timeout=2000)
            elif q["type"]=="select":
                if loc.input_value(timeout=1000):skipped[q["label"]]="Already filled";continue
                loc.select_option(label=answers[q["id"]],timeout=1800)
            else:
                if not loc.is_editable() or loc.input_value(timeout=1000):skipped[q["label"]]="Not empty or editable";continue
                loc.fill(answers[q["id"]],timeout=1800)
            filled.append(q["label"])
        except Exception:skipped[q["label"]]="Could not fill safely"
    return {"filled":filled,"skipped":skipped,"submitted":False}
