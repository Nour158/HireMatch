"""Playwright browser action tool. No click, submit, CAPTCHA solving or login automation.
Only explicitly approved, empty, visible, uniquely labeled fields are filled.
"""
from __future__ import annotations
import queue
import re
import threading
from urllib.parse import urlsplit
from src.application_agent import public_https, origin_of, revision

LABELS={
 "first_name":r"first name|given name",
 "last_name":r"last name|family name|surname",
 "full_name":r"full name|legal name|your name|name",
 "email":r"email(?: address)?|e-mail(?: address)?",
 "phone":r"phone(?: number)?|mobile(?: number)?|telephone(?: number)?",
 "cover_letter":r"cover letter|covering letter|cover message",
 "linkedin":r"linkedin(?: profile| url| profile url)?",
 "portfolio":r"portfolio(?: url| link)?|personal website|website(?: url)?",
}
RESUME_LABEL=r"resume(?:\s*/\s*cv)?|cv(?:\s*/\s*resume)?|upload (?:your )?(?:resume|cv)|attach (?:your )?(?:resume|cv)"

def label_pattern(pattern):
    return re.compile(r"^\s*(?:"+pattern+r")\s*[:*]?\s*$",re.I)

def fill_visible(page, expected_revision, fields, attachment=None, demo_url=None):
    """Fill only top-frame controls, on the exact currently approved page."""
    def current():
        url=page.url
        return (url==demo_url if demo_url else public_https(url)) and revision(url)==expected_revision
    if not current():raise ValueError("The page changed. Confirm the current page again before filling.")
    filled=[];skipped={}
    for key,value in fields.items():
        if not value or key not in LABELS:continue
        if not current():raise ValueError("Page changed during filling; review the form before continuing.")
        try:
            # Intersect label locator with known editable text control types.
            loc=page.get_by_label(label_pattern(LABELS[key])).and_(page.locator(
                "input:not([type]), input[type=text], input[type=email], input[type=tel], input[type=url], textarea"))
            if loc.count()!=1:skipped[key]="missing or ambiguous label";continue
            if not loc.is_visible() or not loc.is_editable():
                skipped[key]="not visible or not editable";continue
            if loc.input_value(timeout=1200).strip():
                skipped[key]="already contains a value";continue
            loc.fill(value,timeout=1800);filled.append(key)
        except Exception:skipped[key]="could not fill safely"
    if attachment:
        if not current():raise ValueError("Page changed before file attachment; review the form.")
        try:
            loc=page.get_by_label(label_pattern(RESUME_LABEL)).and_(page.locator("input[type=file]"))
            if loc.count()!=1:skipped["resume"]="missing or ambiguous resume input"
            elif not loc.is_visible() or not loc.is_enabled():skipped["resume"]="not visible or not enabled"
            elif loc.evaluate("(el) => el.files && el.files.length")>0:skipped["resume"]="already has a file"
            else:loc.set_input_files(attachment,timeout=2000);filled.append("resume")
        except Exception:skipped["resume"]="could not attach safely"
    return {"filled":filled,"skipped":skipped,"submitted":False}

class ApplicationBrowser:
    """Persistent worker so all Playwright calls stay on the same thread."""
    def __init__(self):
        self.commands=queue.Queue(maxsize=2)
        self.lock=threading.Lock()
        self.thread=None
        self.info={"state":"idle","origin":"","page_revision":"","filled":[],"skipped":{},"submitted":False}
    def _set(self,**data):
        with self.lock:self.info.update(data)
    def status(self):
        with self.lock:return dict(self.info)
    def send(self,command,**data):
        with self.lock:
            if self.info["state"] in ("opening","scanning","filling","closing"):raise ValueError("Wait for the current browser action.")
            if self.thread is None or not self.thread.is_alive():
                self.thread=threading.Thread(target=self._run,daemon=True);self.thread.start()
            self.info["state"]={"open":"opening","scan":"scanning","fill":"filling","fill_scanned":"filling","close":"closing"}[command]
            self.info["message"]=""
        try:self.commands.put_nowait((command,data))
        except queue.Full:raise ValueError("Browser action queue is busy.")
        return self.status()
    def _run(self):
        engine=browser=context=None
        demo_url=None
        scan_revision=""
        questions=[]
        def active():
            if context is None:return None
            pages=[p for p in context.pages if not p.is_closed()]
            return pages[-1] if pages else None
        def cleanup():
            nonlocal browser,context
            if browser is not None:
                try:browser.close()
                except Exception:pass
            browser=context=None
        def observe():
            p=active()
            if not p:
                self._set(state="closed",origin="",page_revision="")
                return
            try:p.wait_for_timeout(50)
            except Exception:return
            url=p.url
            allowed=(url==demo_url if demo_url else public_https(url))
            self._set(origin=origin_of(url) if allowed else "",page_revision=revision(url) if allowed else "",
                      page_supported=bool(allowed))
        try:
            while True:
                try:action,data=self.commands.get(timeout=.7)
                except queue.Empty:
                    if context is not None:
                        try:observe()
                        except Exception:pass
                    continue
                try:
                    if action=="open":
                        cleanup()
                        scan_revision="";questions=[]
                        self._set(questions=[],scan_revision="")
                        demo_url=data.get("demo_url")
                        url=data["url"]
                        if not public_https(url) and url!=demo_url:raise ValueError("Unsupported destination.")
                        if engine is None:
                            from playwright.sync_api import sync_playwright
                            engine=sync_playwright().start()
                        for channel in ("msedge","chrome",None):
                            try:
                                kwargs={"headless":False}
                                if channel:kwargs["channel"]=channel
                                browser=engine.chromium.launch(**kwargs)
                                break
                            except Exception:browser=None
                        if browser is None:raise RuntimeError("Install Playwright and use an installed Edge or Chrome.")
                        context=browser.new_context(accept_downloads=False)
                        page=context.new_page()
                        page.goto(url,wait_until="domcontentloaded",timeout=30000)
                        self._set(state="ready",filled=[],skipped={},submitted=False,message="Open the application form on the official site, then confirm the current destination in HireMatch.")
                        observe()
                    elif action=="scan":
                        from src.form_agent import scan_form
                        p=active()
                        if p is None:raise ValueError("Application browser is closed.")
                        questions=scan_form(p,data["page_revision"],data["fields"],demo_url)
                        scan_revision=data["page_revision"]
                        self._set(state="ready",questions=questions,scan_revision=scan_revision,filled=[],skipped={},
                                  message="Form scanned. Review and edit proposed answers before filling.")
                        observe()
                    elif action=="fill_scanned":
                        from src.form_agent import fill_scanned
                        p=active()
                        if p is None:raise ValueError("Application browser is closed.")
                        if not scan_revision or scan_revision!=data["page_revision"]:raise ValueError("Scan the current form first.")
                        result=fill_scanned(p,scan_revision,questions,data["answers"],data.get("attachment"),demo_url)
                        # Clear proposed values from worker status once used.
                        questions=[];scan_revision=""
                        self._set(state="ready",questions=[],scan_revision="",**result,
                                  message="Approved answers entered. Review populated and skipped fields. Nothing has been submitted.")
                        observe()
                    elif action=="fill":
                        p=active()
                        if p is None:raise ValueError("Application browser is closed.")
                        result=fill_visible(p,data["page_revision"],data["fields"],data.get("attachment"),demo_url=demo_url)
                        self._set(state="ready",**result,message="Form fill attempted. Review populated and skipped fields. Nothing has been submitted.")
                        observe()
                    elif action=="close":
                        cleanup();questions=[];scan_revision="";self._set(state="closed",origin="",page_revision="",questions=[],scan_revision="",message="Application browser closed.",filled=[],skipped={},submitted=False)
                except Exception as e:
                    message=str(e) if isinstance(e,ValueError) else "Browser action failed. Check Playwright, Edge/Chrome, page availability and site restrictions."
                    self._set(state="error",message=message)
                    if context is not None:
                        try:observe()
                        except Exception:pass
                finally:
                    # Don't retain approved contact data or attachment bytes in worker locals.
                    data.clear()
        finally:
            cleanup()
            if engine is not None:engine.stop()
