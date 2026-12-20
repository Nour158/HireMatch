# HireMatch local application
Run this after notebooks 04, 05, 07 and 08, using the Python 3.12 GPU environment created for SBERT.

```powershell
cd D:\HireMatch
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" -m pip install pypdf python-docx
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" hirematch_app.py
```

Open http://127.0.0.1:8765 in your browser. Press Ctrl+C to stop the server.

The application does not need Streamlit, Flask, or a cloud host. The server is loopback-only, uses your local trained SBERT and cached retrieval model, and accepts text, PDF and DOCX resumes. It does not persist CVs. Scanned PDFs are not OCR'd. Do not expose the local HTTP server to a network; this is an academic demo.

The source-by-source permissions must have been reviewed for the intended use. Set `$env:HIREMATCH_SOURCES = "mena"` (or `"remotive"`) if only one source is permitted. Do not commit secrets, private CVs, raw listings, or trained artifact files without permission. API refresh is optional and read-only; it uses the environment variable APIFY_API_TOKEN or APIFY_TOKEN and never starts an actor. Confirm job availability yourself. Remotive's public data is delayed; link back to Remotive listings.

The application improves entry-level detection to identify explicit fresh-graduate wording in descriptions in addition to titles. The previous notebook 08 metric artifacts therefore represent the earlier title-only implementation. After installing this package, rerun Notebook 08 and save updated metrics before the final demonstration. Do not tune evaluation thresholds using live jobs.

## Run checks
```powershell
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" -m unittest discover -s tests -p "test_person3_app.py" -v
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" -m unittest discover -s tests -p "test_person3_agent.py" -v
```

Notebook 09 runs the application backend on fictional profiles and summarizes saved benchmark results. The independent human-labeled pilot remains pending; do not claim live ranking accuracy from these smoke tests.
