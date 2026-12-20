"""Read-only job sources and local snapshots for the HireMatch academic demo.

A successful response is not proof that a position remains open. No actor runs
are started here. API tokens stay in environment variables.
"""
from __future__ import annotations
import hashlib
import json
import os
import time
from urllib.error import HTTPError
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from src.person3_models import clean_text

ACTOR_ID = "7fFHywJWcwOwygK2H"
SOURCES = {
    "mena": ("MENA / Apify", "mena/mena_api_verified.json", "mena/mena_jobs_snapshot.json"),
    "remotive": ("Remotive", "remotive_snapshot.json"),
    "jobicy": ("Jobicy", "jobicy_snapshot.json"),
    "arbeitnow": ("Arbeitnow", "arbeitnow_snapshot.json"),
}
REMOTE_URL = "https://remotive.com/api/remote-jobs"
APIFY_URL = f"https://api.apify.com/v2/actors/{ACTOR_ID}/runs/last/dataset/items"
JOBICY_URL = "https://jobicy.com/api/jobs"
ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"
COOLDOWNS = {"mena":3600,"remotive":21600,"jobicy":3600,"arbeitnow":3600}
CAPS = {"mena":100,"remotive":500,"jobicy":200,"arbeitnow":600}
MAX_BYTES = 32 * 1024 * 1024

class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch_json(url, token=None):
    headers = {"Accept": "application/json", "User-Agent": "HireMatch-academic-demo/1.0"}
    if token:
        headers["Authorization"] = "Bearer " + token
    with build_opener(_NoRedirect()).open(Request(url, headers=headers), timeout=25) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Response exceeds configured size limit")
    return json.loads(data.decode("utf-8-sig"))

def _rows(payload):
    if isinstance(payload, dict):
        payload = payload.get("jobs", payload.get("items", payload.get("data")))
    if not isinstance(payload, list):
        raise ValueError("Expected a list of jobs")
    return [r for r in payload if isinstance(r, dict)]

def _value(value):
    if isinstance(value, (list, tuple)):
        return "; ".join(_value(x) for x in value if x)
    if isinstance(value, dict):
        return _value(value.get("name") or value.get("location") or "")
    return str(value or "").strip()

def _url(value):
    v = _value(value)
    try:
        u = urlparse(v)
        return v if u.scheme in ("http", "https") and u.netloc and not u.username and not u.password else ""
    except ValueError:
        return ""

def _date(value, now):
    try:
        d = datetime.fromisoformat(_value(value).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return max(0, (now-d).days) if d <= now else None
    except (ValueError, TypeError):
        return None

def normalize_job(row, source, *, fetched_at="", now=None):
    now = now or datetime.now(timezone.utc)
    if source == "jobicy":
        row = {**row, "title":row.get("jobTitle"), "company_name":row.get("companyName"),
               "location":row.get("jobGeo"), "description":row.get("jobDescription"),
               "publication_date":row.get("pubDate"), "remote":True}
    elif source == "arbeitnow":
        try:
            posted = datetime.fromtimestamp(float(row.get("created_at")),timezone.utc).isoformat()
        except (ValueError,TypeError,OverflowError,OSError):
            posted = ""
        row = {**row, "publication_date":posted or row.get("publication_date")}
    title = clean_text(_value(row.get("title")))
    desc = clean_text(_value(row.get("description")))
    url = _url(row.get("url")) or _url(row.get("applyUrl"))
    if not title or not desc or not url:
        return None
    employer = clean_text(_value(row.get("company_name") or row.get("company")))
    location = _value(row.get("candidate_required_location") or row.get("location") or row.get("locations") or row.get("countries"))
    posted = _value(row.get("publication_date") or row.get("postedAt"))
    identity = hashlib.sha256((title.casefold()+"|"+employer.casefold()+"|"+location.casefold()+"|"+desc.casefold()).encode()).hexdigest()[:20]
    return {
        "job_id": identity, "title": title, "company": employer,
        "location": location, "source": SOURCES[source][0], "source_key": source,
        "job_url": url, "job_text": title + ". " + desc,
        "description": desc, "posted_at": posted, "posted_age_days": _date(posted, now),
        "snapshot_fetched_at": fetched_at, "listing_status": "unverified_snapshot",
        "remote": row.get("remote") is True or source=="remotive",
    }

def deduplicate(jobs):
    out, ids, urls = [], set(), set()
    for job in jobs:
        # Keep the original source's link, including the Remotive listing URL.
        url = job["job_url"].rstrip("/")
        if job["job_id"] in ids or url in urls:
            continue
        ids.add(job["job_id"]); urls.add(url); out.append(job)
    return out

class JobRepository:
    def __init__(self, root, *, permitted_sources=("mena", "remotive"),
                 fetch=fetch_json, max_jobs=600):
        self.live = Path(root)/"data"/"live_jobs"
        self.permitted_sources = tuple(permitted_sources)
        if not set(self.permitted_sources).issubset(SOURCES):
            raise ValueError("Unknown job source")
        self.fetch = fetch
        self.max_jobs = int(max_jobs)
        if not 1 <= self.max_jobs <= 600:
            raise ValueError("max_jobs must be between 1 and 600")

    def _limit(self, source):
        return min(self.max_jobs,CAPS[source])

    def _cache_path(self, source, suffix=".json"):
        return self.live/"person3_cache"/(source+suffix)

    def _write(self, path, payload):
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp=path.with_suffix(path.suffix+".tmp")
        tmp.write_text(json.dumps(payload,ensure_ascii=False),encoding="utf-8")
        tmp.replace(path)

    def _refresh(self, source):
        limit = self._limit(source)
        partial = ""
        if source == "mena":
            token = os.environ.get("APIFY_API_TOKEN") or os.environ.get("APIFY_TOKEN")
            if not token or "..." in token:
                raise ValueError("Apify token missing or masked")
            rows = _rows(self.fetch(APIFY_URL+"?"+urlencode({"status":"SUCCEEDED","clean":"true","limit":limit}), token=token))
        elif source == "remotive":
            rows = _rows(self.fetch(REMOTE_URL+"?"+urlencode({"limit":limit})))
        elif source == "jobicy":
            params = {"count":min(100,limit)}
            payload = self.fetch(JOBICY_URL+"?"+urlencode(params))
            rows = _rows(payload)
            cursor = payload.get("nextCursor") if isinstance(payload,dict) else None
            if isinstance(cursor,str) and cursor and len(rows)<limit:
                time.sleep(1.1)
                try:
                    # Preserve filters and only use the fixed official API origin.
                    rows += _rows(self.fetch(JOBICY_URL+"?"+urlencode({**params,"cursor":cursor})))
                except Exception as exc:
                    partial = type(exc).__name__
                    self._record_attempt(source, exc)
        elif source == "arbeitnow":
            payload = self.fetch(ARBEITNOW_URL+"?page=1")
            rows = _rows(payload)
            links = payload.get("links",{}) if isinstance(payload,dict) else {}
            if isinstance(links,dict) and links.get("next") and len(rows)<limit:
                try:
                    rows += _rows(self.fetch(ARBEITNOW_URL+"?page=2"))
                except Exception as exc:
                    partial = type(exc).__name__
                    self._record_attempt(source, exc)
        else:
            raise ValueError("Unknown source")
        rows = rows[:limit]
        if not rows:
            raise ValueError("Empty API response; keeping prior snapshots")
        fetched = datetime.now(timezone.utc).isoformat()
        self._write(self._cache_path(source),{"fetched_at":fetched,"jobs":rows,"partial_error":partial})
        return rows, fetched, partial

    def _record_attempt(self, source, error=None):
        seconds = COOLDOWNS[source]
        if isinstance(error,HTTPError) and error.code==429:
            # A long conservative delay if the provider gives a nonnumeric header.
            try:seconds=max(seconds,int(error.headers.get("Retry-After",seconds)))
            except (ValueError,TypeError,AttributeError):seconds=max(seconds,86400)
        self._write(self._cache_path(source,".attempt.json"),{"retry_after":time.time()+seconds})

    def _cooldown(self, source):
        try:
            return float(json.loads(self._cache_path(source,".attempt.json").read_text(encoding="utf-8"))["retry_after"])>time.time()
        except (OSError,ValueError,TypeError,KeyError):
            return False

    def _local(self, source):
        paths = [self.live/"person3_cache"/(source+".json")] + [self.live/x for x in SOURCES[source][1:]]
        for path in paths:
            if not path.is_file():
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8-sig"))
                rows = _rows(payload)[:self._limit(source)]
                if rows:
                    fetched = payload.get("fetched_at","") if isinstance(payload,dict) else ""
                    return rows, fetched
            except (OSError, ValueError, TypeError):
                continue
        return [], ""

    def collect(self, refresh=False):
        jobs, diagnostics = [], []
        for source in self.permitted_sources:
            mode, error = "local_snapshot", ""
            rows, fetched = [], ""
            if refresh:
                if self._cooldown(source):
                    mode="cooldown_snapshot"
                else:
                    try:
                        self._record_attempt(source)
                        rows, fetched, error = self._refresh(source)
                        mode = "api_read_partial" if error else "api_read"
                    except Exception as exc:
                        # Avoid exposing tokens, request headers, or response bodies.
                        error=type(exc).__name__
                        mode="fallback_snapshot"
                        try:self._record_attempt(source,exc)
                        except OSError:pass
            if mode not in ("api_read","api_read_partial"):
                rows, fetched = self._local(source)
            normalized = [normalize_job(r,source,fetched_at=fetched) for r in rows]
            valid = [j for j in normalized if j]
            jobs.extend(valid)
            diagnostics.append({"source":source,"mode":mode,"received":len(rows),"usable":len(valid),"error_type":error,"fetched_at":fetched,"request_cap":self._limit(source)})
        return deduplicate(jobs), diagnostics
