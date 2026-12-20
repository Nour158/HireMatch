# CV-to-application automatic prefilling

Requires the existing HireMatch application and Application Agent Upgrade.

1. Stop the existing server using Ctrl+C.
2. Extract this patch to the repository root, replacing the supplied files.
3. Restart `hirematch_app.py` using the existing SBERT GPU Python environment.
4. Hard-refresh HireMatch (Ctrl+F5), select the CV and run a new job analysis.
5. Click Prepare application beside a listing. Detected contact fields and an editable cover message appear automatically.
6. Review/edit, choose Apply or Don't apply. Apply opens the official listing; after navigating to the application form, explicitly approve filling in the confirmed destination browser.

The extractor uses the original PDF/DOCX/TXT text and embedded contact links before matching normalization. It conservatively recognizes header name, email, phone, LinkedIn and portfolio/GitHub. Multi-part names remain unsplit when ambiguous; missing or conflicting fields remain blank. Contact details are stored transiently in the local application session and not exported in the career report. The user must review the draft; no automatic final submission is implemented. Scanned PDFs still require OCR outside this application.

Run:
```powershell
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" -m unittest discover -s tests -p "test_cv_contacts.py" -v
```

The PDF fixture test uses reportlab only for generating its fictional example. If reportlab is not installed it is skipped; normal PDF parsing uses pypdf. This is a heuristic extraction test, not a measured contact extraction accuracy on a real CV corpus.
