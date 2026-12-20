"""Conservative local extraction of applicant-supplied CV fields.
No inference of missing contact information, nationality or qualifications.
"""
from __future__ import annotations
import re
import unicodedata
from urllib.parse import urlsplit
from src.person3_models import clean_text

EMAIL=re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}(?![\w.])")
PHONE=re.compile(r"(?<![\w\d])(?:\+?\d[ \t().\-]{0,3}){9,14}\d(?![\w\d])")
LINKEDIN=re.compile(r"(?:(?:https?://)?(?:www\.)?)linkedin\.com/in/[A-Za-z0-9_%\-]+/?",re.I)
GITHUB=re.compile(r"(?:(?:https?://)?(?:www\.)?)github\.com/[A-Za-z0-9_\-]+/?",re.I)
ROLE_WORDS=re.compile(r"\b(?:resume|curriculum|vitae|cv|profile|engineer|engineering|developer|scientist|analyst|manager|student|graduate|professional|summary|education|experience|skills|contact|department|university|portfolio|intern|fictional|example|seeking|data|robotics|artificial|intelligence|business|software|python)\b",re.I)

def _unique(items, key=lambda x:x.casefold()):
    out={}
    for x in items:
        if x and key(x) not in out:out[key(x)]=x
    return next(iter(out.values())) if len(out)==1 else ""

def _name_candidate(line):
    line=re.sub(r"\s+"," ",line).strip(" |—–-:")
    line=re.sub(r"^(?:full\s+name|name)\s*:\s*","",line,flags=re.I)
    words=line.split()
    if not 2<=len(words)<=5 or len(line)>90 or ROLE_WORDS.search(line):
        return ""
    if not all(all(ch.isalpha() or ch in "'’-." for ch in w) and any(ch.isalpha() for ch in w) for w in words):
        return ""
    # Accept uppercase, title-case and uncased scripts. Avoid prose-like lowercase lines.
    if not all(w[0].isupper() or not w[0].islower() for w in words):
        return ""
    return line

def _name(lines):
    explicit=[]
    for line in lines[:12]:
        if re.match(r"^(?:full\s+name|name)\s*:",line,re.I):
            v=_name_candidate(line)
            if v:explicit.append(v)
    if explicit:return _unique(explicit)
    # First credible heading only; do not search experience / reference sections.
    for line in lines[:3]:
        if re.search(r"\b(?:professional summary|education|experience|skills)\b",line,re.I):break
        v=_name_candidate(line)
        if v:return v
        leading=re.match(r"^([A-Z][A-Z'’.-]+(?:\s+[A-Z][A-Z'’.-]+){1,3})(?:\s+[—–|]|\s+[A-Z][a-z])",line)
        if leading:
            v=_name_candidate(leading.group(1))
            if v:return v
    return ""

def _https(raw):
    raw=raw.strip(" \t\r\n.,;:()[]<>")
    if raw.startswith("http://"):raw="https://"+raw[7:]
    if not raw.startswith("https://"):raw="https://"+raw
    try:
        u=urlsplit(raw)
        if not u.hostname or u.username or u.password or "." not in u.hostname:return ""
        return raw.rstrip("/")
    except ValueError:return ""

def parse_cv_contacts(raw, embedded_links=()):
    raw=unicodedata.normalize("NFKC",str(raw or ""))
    lines=[re.sub(r"[\t\u00a0]+"," ",line).strip() for line in raw.splitlines() if line.strip()]
    head_lines=[]
    for line in lines[:15]:
        if re.match(r"^(?:professional summary|career objective|profile summary|summary|about me|education|work experience|technical skills)\b",line,re.I):break
        head_lines.append(line)
    header="\n".join(head_lines or lines[:5])[:2200]
    embedded=[str(x) for x in embedded_links if isinstance(x,str) and len(x)<=500]
    full_name=_name(lines)
    words=full_name.split()
    # Do not guess compound surnames or multi-part name decompositions.
    first,last=(words[0],words[1]) if len(words)==2 else ("","")
    emails=EMAIL.findall(header)
    if not emails:
        emails=[m for x in embedded if x.lower().startswith("mailto:") for m in EMAIL.findall(x)]
    email=_unique(emails)
    phones=[]
    for line in header.splitlines():
        for match in PHONE.findall(line):
            digits=re.sub(r"\D","",match)
            if 10<=len(digits)<=15 and not re.search(r"\b(?:19|20)\d{2}\s*[-–]\s*(?:19|20)\d{2}\b",match):
                phones.append(match.strip())
    if not phones:
        phones=[x[4:] for x in embedded if x.lower().startswith("tel:") and re.fullmatch(r"[+\d ()-]{10,24}",x[4:])]
        phones=[x for x in phones if 10<=len(re.sub(r"\D","",x))<=15]
    phone=_unique(phones,key=lambda x:re.sub(r"\D","",x))
    # Prefer explicit header and embedded contact links over URLs in project descriptions.
    links=header+"\n"+"\n".join(embedded)
    linkedin=_unique([_https(x) for x in LINKEDIN.findall(links)])
    github=_unique([_https(x) for x in GITHUB.findall(links)])
    portfolios=[]
    for line in header.splitlines():
        match=re.search(r"\b(?:portfolio|personal website|website)\s*:\s*(https?://[^\s|—–]+)",line,re.I)
        if match:portfolios.append(_https(match.group(1)))
    portfolio=_unique(portfolios) if portfolios else github
    fields={"first_name":first,"last_name":last,"full_name":full_name,"email":email,
            "phone":phone,"linkedin":linkedin,"portfolio":portfolio}
    # Prefer a professional summary to the noisy contact header in a cover message.
    summary=re.search(r"(?im)\b(?:professional summary|career objective|profile summary|summary|about me)\s*[:—–-]?\s*",raw)
    background=raw[summary.end():] if summary else "\n".join(lines[1:] if full_name else lines)
    next_section=re.search(r"(?im)^\s*(?:education|experience|work experience|professional experience|technical skills|projects|certifications)\s*[:—–-]?\s*$",background)
    if summary and next_section and next_section.start()>0:background=background[:next_section.start()]
    # Remove contact-like tokens from the draft excerpt, even when bare URLs were printed.
    background=EMAIL.sub(" ",background)
    background=PHONE.sub(" ",background)
    background=LINKEDIN.sub(" ",background);background=GITHUB.sub(" ",background)
    background=clean_text(background)
    # Only explicit labelled facts, never infer years of experience from dates.
    fact_patterns={
      "city":r"city|current city","country":r"country|country of residence",
      "degree":r"degree|highest degree","university":r"university|institution",
      "major":r"major|field of study","graduation_year":r"graduation year|expected graduation year",
      "current_title":r"current job title|current position","employer":r"current employer|current company",
      "years_experience":r"years of experience|years experience",
      "skills":r"skills|technical skills","experience":r"relevant experience|work experience",
      "motivation":r"motivation|reason for applying"
    }
    facts={}
    for key,pat in fact_patterns.items():
        vals=re.findall(r"(?im)^\s*(?:"+pat+r")\s*:\s*([^\r\n]+)",raw)
        value=_unique([clean_text(v) for v in vals if clean_text(v)])
        if value:facts[key]=value[:3000]
    def section(pattern):
        m=re.search(r"(?im)^\s*(?:"+pattern+r")\s*[:—–-]?\s*$",raw)
        if not m:return ""
        body=raw[m.end():m.end()+1500]
        stop=re.search(r"(?im)^\s*(?:education|work experience|professional experience|experience|technical skills|skills|projects|certifications|languages|awards|interests|professional summary|summary)\s*[:—–-]?\s*$",body)
        return body[:stop.start()].strip() if stop else body.strip()
    education=section("education|academic background")
    if education:
        edu_lines=[clean_text(v) for v in education.splitlines() if clean_text(v)]
        if "degree" not in facts:
            degree=_unique([v for v in edu_lines if re.match(r"(?i)^(?:bachelor(?:'s)?|master(?:'s)?|doctorate|ph\.?d\.?|b\.?sc\.?|m\.?sc\.?|b\.?eng\.?|m\.?eng\.?)\b",v)])
            if degree:facts["degree"]=degree[:200]
        if "university" not in facts:
            institution=_unique([v for v in edu_lines if re.search(r"\b(?:university|academy|college|institute)\b",v,re.I)])
            if institution:facts["university"]=institution[:250]
    if "skills" not in facts:
        skill_section=clean_text(section("technical skills|skills"))
        if skill_section:facts["skills"]=skill_section[:700]
    if "experience" not in facts:
        exp_section=clean_text(section("work experience|professional experience|relevant experience"))
        if exp_section:facts["experience"]=exp_section[:900]
    if background:facts["profile_summary"]=background[:700]
    return {"fields":fields,"facts":facts,"background":background[:700],
            "detected_fields":[k for k,v in fields.items() if v]}
