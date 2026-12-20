"""Bounded, transparent task-planning agent for applicant-side guidance.

The planner chooses tools and fallback actions. It uses frozen SBERT for
semantic ranking and extractive career evidence, not an LLM or a hiring decision.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from src.person3_models import clean_text

DOMAINS = {
    "Any field": r".+",
    "Software/IT": r"software|developer|full.stack|front.end|back.end|devops|cybersecurity|cloud engineer|IT specialist|مبرمج|تطوير البرمجيات",
    "AI/Data": r"data scien|data analy|machine learning|artificial intelligence|ai engineer|computer vision|nlp|data engineer|analytics|AI specialist|AI research|MLOps|deep learning|ذكاء اصطناعي|تحليل البيانات",
    "Robotics/Automation": r"robot|mechatron|automation|embedded|control systems|autonomous systems|industrial control|plc engineer|\bros2?\b|روبوت|ميكاترون|أتمتة",
    "Business": r"business|account|financ|marketing|operations|product|sales|محاسب|تسويق|مالية",
}
COUNTRIES = {
    "Worldwide": r"(?!)",
    "Egypt": r"egypt|cairo|giza|alexandria|مصر|القاهرة|الجيزة|الإسكندرية",
    "UAE": r"\buae\b|united arab emirates|dubai|abu dhabi|sharjah|ajman|الإمارات|دبي",
    "Saudi Arabia": r"saudi|riyadh|jeddah|dammam|السعودية|الرياض|جدة",
    "Jordan": r"jordan|amman|الأردن|عمان",
    "Kuwait": r"kuwait|الكويت", "Qatar": r"qatar|doha|قطر",
    "Bahrain": r"bahrain|manama|البحرين", "Oman": r"\boman\b|muscat|سلطنة عمان",
    "Morocco": r"morocco|casablanca|rabat|المغرب", "Tunisia": r"tunisia|tunis|تونس",
    "United States": r"\b(?:usa|u\.s\.a?\.?|united states|new york|san francisco|seattle|chicago|boston|austin|california|texas|los angeles|washington dc)\b",
    "Canada": r"canada|toronto|montreal|montréal|vancouver|ottawa",
    "United Kingdom": r"\buk\b|united kingdom|england|scotland|london|manchester|edinburgh|birmingham",
    "Germany": r"germany|deutschland|berlin|munich|münchen|hamburg|frankfurt|düsseldorf|stuttgart|köln|cologne|leipzig",
    "France": r"france|paris|lyon|marseille|toulouse",
    "Netherlands": r"netherlands|amsterdam|rotterdam|utrecht|eindhoven",
    "Spain": r"spain|españa|madrid|barcelona",
    "Italy": r"italy|italia|rome|roma|milan|milano",
    "Portugal": r"portugal|lisbon|lisboa|porto", "Ireland": r"ireland|dublin|cork",
    "Switzerland": r"switzerland|zürich|zurich|geneva|basel|lausanne",
    "Sweden": r"sweden|stockholm|gothenburg", "Denmark": r"denmark|copenhagen",
    "Belgium": r"belgium|brussels|antwerp|gent", "Austria": r"austria|vienna|wien",
    "Poland": r"poland|warsaw|krakow|kraków|wrocław",
    "Australia": r"australia|sydney|melbourne|brisbane|perth", "New Zealand": r"new zealand|auckland|wellington",
    "India": r"\bindia\b|bengaluru|bangalore|mumbai|delhi|hyderabad|pune",
    "Singapore": r"singapore", "Malaysia": r"malaysia|kuala lumpur",
    "Japan": r"japan|tokyo|osaka", "South Korea": r"south korea|seoul",
    "Turkey": r"turkey|türkiye|istanbul|ankara",
    "Brazil": r"brazil|brasil|são paulo|rio de janeiro", "Mexico": r"mexico|méxico",
    "South Africa": r"south africa|cape town|johannesburg",

}
ENTRY = r"\b(?:intern(?:ship)?|graduate|junior|entry[ -]level|trainee)\b|متدرب|حديث التخرج"
ENTRY_DESCRIPTION = (
    r"\b(?:fresh graduates?|recent graduates?|early[ -]career|"
    r"entry[ -]level (?:role|position|candidate|opportunity)|"
    r"no (?:prior |professional |previous )?experience (?:is )?required|"
    r"0\s*(?:-|–|to)\s*[12] years? (?:of )?(?:relevant )?experience)\b"
    r"|حديث[و ي]? التخرج|بدون خبرة"
)
SENIOR = r"\b(?:senior|director|head of|principal|lead|chief|vice president|vp)\b"

@dataclass(frozen=True)
class CareerRequest:
    profile: str
    target_field: str
    countries: tuple[str,...] = ("Egypt",)
    entry_level: bool = True
    include_remote: bool = True
    include_uncertain: bool = False
    top_k: int = 5
    max_posted_age_days: int | None = None
    include_unknown_age: bool = False
    keywords: tuple[str,...] = ()

def location_status(job, request):
    text = str(job.get("location") or "")
    if job.get("remote") and not request.include_remote:
        return "excluded"
    if re.search(r"\bworldwide\b|\banywhere\b|globally|حول العالم",text,re.I):
        return "global_remote" if request.include_remote and job.get("remote") else "uncertain"
    if "Worldwide" in request.countries:
        # A destination preference, NOT confirmation of work authorization.
        return "worldwide_destination" if text.strip() and not re.fullmatch(r"remote|unknown|n/?a|not specified",text.strip(),re.I) else "uncertain"
    if any(re.search(COUNTRIES[c],text,re.I) for c in request.countries):
        if job.get("remote") and not request.include_remote:
            return "excluded"
        return "requested_location"
    if any(re.search(pattern,text,re.I) for pattern in COUNTRIES.values()):
        return "excluded"
    if re.search(r"\b(?:Hong Kong|Taiwan|China|Russia|Indonesia|Philippines|Vietnam|Thailand|Israel|Pakistan|Bangladesh|Argentina|Chile|Colombia)\b",text,re.I):
        return "excluded"
    # A region such as Europe, EMEA, APAC or LATAM does not confirm
    # eligibility for any specific selected country; explicit opt-in required.
    return "uncertain"

def _has(text, phrase):
    # Whole phrase match, not substring. Short ambiguous aliases avoided.
    if len(phrase) < 3 or not phrase.strip():
        return False
    pat = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
    return bool(re.search(pat,text,re.I))

def _skills(evidence, profile, limit=12):
    result, seen = [], set()
    for hit in evidence:
        if "skills" not in hit["section"] and "software" not in hit["section"]:
            continue
        for skill in hit["evidence"].split(";"):
            skill=skill.strip()
            if len(skill)<3 or len(skill)>100 or skill.casefold() in seen:
                continue
            seen.add(skill.casefold())
            result.append({"skill":skill,"found_in_profile":_has(profile,skill),
                           "occupation":hit["title"],"source_url":hit["source_url"]})
            if len(result)>=limit:
                return result
    return result

class CareerAgent:
    def __init__(self, repository, matcher, retriever):
        self.repository, self.matcher, self.retriever = repository, matcher, retriever

    def run(self, request, *, refresh=False):
        if request.target_field not in DOMAINS:
            raise ValueError("Unknown career field")
        if not request.countries or not set(request.countries).issubset(COUNTRIES):
            raise ValueError("Select supported countries")
        if not 1<=request.top_k<=20:
            raise ValueError("top_k must be between 1 and 20")
        profile=clean_text(request.profile)
        if not profile:
            raise ValueError("Profile is empty")
        trace=[]
        def step(tool, decision, **details):
            trace.append({"step":len(trace)+1,"tool":tool,"decision":decision,**details})
        plan=["collect_jobs","filter_preferences","rank_jobs","retrieve_career_evidence","compare_skills","compose_guidance"]
        step("planner","Plan bounded applicant-side workflow", plan=plan)
        jobs, diagnostics=self.repository.collect(refresh=refresh)
        step("job_repository","Use API read if requested; otherwise snapshots", count=len(jobs), sources=diagnostics)
        pool=[]
        location_count=age_count=keyword_count=0
        if request.max_posted_age_days is not None and (type(request.max_posted_age_days) is not int or not 1<=request.max_posted_age_days<=365):
            raise ValueError("Posting age must be 1–365 days or unrestricted")
        for row in jobs:
            status=location_status(row,request)
            if status=="excluded" or (status=="uncertain" and not request.include_uncertain):
                continue
            location_count += 1
            age=row.get("posted_age_days")
            if request.max_posted_age_days is not None:
                if age is None and not request.include_unknown_age:
                    continue
                if age is not None and age>request.max_posted_age_days:
                    continue
            age_count += 1
            if request.keywords and not any(re.search(r"(?<!\w)"+re.escape(k)+r"(?!\w)", row["title"],re.I) for k in request.keywords):
                continue
            keyword_count += 1
            if request.entry_level and re.search(SENIOR,row["title"],re.I):
                continue
            title_entry = bool(re.search(ENTRY,row["title"],re.I))
            text_entry = bool(re.search(ENTRY_DESCRIPTION,row.get("description") or "",re.I))
            pool.append({**row,"location_status":status,
                         "entry_level_signal":title_entry or text_entry,
                         "entry_level_basis":"title" if title_entry else "description" if text_entry else "not detected",
                         "target_field_signal":bool(re.search(DOMAINS[request.target_field],row["title"],re.I))})
        direct=[j for j in pool if j["target_field_signal"]]
        if request.entry_level:
            direct=[j for j in direct if j["entry_level_signal"]]
        step("preference_filter","Keep target-field titles and explicit entry signals in titles or descriptions when requested",
             location_filtered_count=location_count, freshness_filtered_count=age_count,
             keyword_filtered_count=keyword_count, non_senior_pool=len(pool), direct_count=len(direct))
        # Fallback never loosens geography or includes senior titles. Offer other
        # opportunities separately; do not call them target-field matches.
        alternatives=[]
        if len(direct)<request.top_k:
            direct_ids={x["job_id"] for x in direct}
            alternatives=[j for j in pool if j["job_id"] not in direct_ids and
                          (not request.entry_level or j["entry_level_signal"])]
            step("planner","Insufficient direct listings; search related alternatives without relaxing location or senior-title filter",
                 alternatives_count=len(alternatives))
        ranked=self.matcher.rank(profile,direct,k=request.top_k) if direct else []
        related=self.matcher.rank(profile,alternatives,k=request.top_k-len(ranked)) if alternatives and len(ranked)<request.top_k else []
        # Put potential alternatives in a separate group; score labels are model
        # categories, not confirmation of fit or citizenship/work authorization.
        step("frozen_sbert","Rank by saved model and validation thresholds",
             direct_ranked=len(ranked), alternative_ranked=len(related))
        query=request.target_field+" career skills "+profile[:1200]
        evidence=self.retriever.retrieve(query,k=5)
        step("career_retriever","Retrieve attributed occupation evidence", count=len(evidence))
        skills=_skills(evidence,profile)
        step("skill_comparison","Compare retrieved occupation skill phrases with profile text",
             compared=len(skills), found=sum(x["found_in_profile"] for x in skills))
        warnings=["Listings are snapshots; confirm availability, qualifications, geographic and work authorization requirements via original links.",
                  "Model compatibility categories measure text similarity, not hiring probability.",
                  "Occupation skills are career guidance, not necessarily requirements of any listed job.",
                  "Absence of a phrase is not proof the candidate lacks the skill."]
        if "Worldwide" in request.countries:
            warnings.append("Worldwide destinations include location-restricted jobs; check relocation, citizenship, visa and remote eligibility yourself.")
        warnings.append("Public feeds have finite coverage and may be delayed; Apify is the last successful MENA run, not a new scrape.")
        if not ranked:
            warnings.append("No direct listing satisfies the configured title and location signals.")
        if related:
            warnings.append("Alternatives are not target-field matches; inspect relevance before applying.")
        if request.target_field=="Robotics/Automation" and not ranked:
            warnings.append("Expand robotics employer coverage separately; no vacancy is invented.")
        if not evidence:
            warnings.append("No career evidence retrieved; skill guidance omitted.")
        actions=[]
        for j in ranked+related:
            actions.append({"action":"Review original listing","title":j["title"],"url":j["job_url"]})
        for x in [s for s in skills if not s["found_in_profile"]][:3]:
            actions.append({"action":"Review or learn this occupational skill (if relevant)",
                            "skill":x["skill"],"source_url":x["source_url"]})
        step("compose_guidance","Return separate ranked groups, source links, evidence and actions")
        return {"target_field":request.target_field,"countries":list(request.countries),
                "direct_jobs":ranked,"alternative_jobs":related,"career_evidence":evidence,
                "occupational_skill_review":skills,"next_actions":actions,"warnings":warnings,
                "trace":trace,"job_pool_count":len(jobs),
                "search_summary":{"location_count":location_count,"freshness_count":age_count,
                    "keyword_count":keyword_count,"direct_candidates":len(direct),
                    "direct_shown":len(ranked),"alternatives_shown":len(related),
                    "max_posted_age_days":request.max_posted_age_days,
                    "include_unknown_age":request.include_unknown_age,"keywords":list(request.keywords),
                    "entry_level":request.entry_level},
                "sources":diagnostics}
