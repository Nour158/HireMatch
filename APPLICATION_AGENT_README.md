# HireMatch — Human-in-the-loop application actions

This extension adds an editable application draft, explicit approval/decline, browser form filling and an action audit trail. It builds on the existing HireMatch final application; it does not retrain the classifier. The cover message is a deterministic draft based on the supplied profile excerpt, not an LLM-generated new qualification.

## Setup on Windows
1. Stop the existing HireMatch server (Ctrl+C).
2. Extract this archive at D:\HireMatch, replacing the indicated application files.
3. Install Playwright into the existing GPU environment:

```powershell
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" -m pip install playwright
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" hirematch_app.py
```

Open http://127.0.0.1:8765. Hard-refresh the page if necessary (Ctrl+F5).
The tool tries installed Microsoft Edge, Google Chrome, then Playwright Chromium. If neither installed browser can be controlled, optional fallback:
```powershell
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" -m playwright install chromium
```

## Demonstrate without contacting an employer
- Click **Try demo form**.
- Review/edit the fictional application draft.
- Choose **Don't apply** to demonstrate that no browser action is taken.
- Open the demo again; choose **Apply — open form**.
- A separate browser opens a fictional application page served locally, without any submission endpoint.
- Return to HireMatch, verify that the displayed destination is the local demo server, click **Fill approved fields**, and confirm.
- Show the populated demo fields and the execution status. Close assistance when done.

## Real application flow
1. Run normal CV analysis, then click **Prepare application** on a selected listing.
2. Review the original listing, posting age, requirements, and the model category. Enter or edit your own contact details. The agent does not infer claims about qualifications or eligibility.
3. Apply opens the original official public HTTPS listing in a separate ephemeral browser context; manually navigate to its application form and sign in if necessary.
4. Check the actual destination shown in HireMatch. Approve **Fill approved fields**. Optional: select a CV and check the explicit attachment choice.
5. The tool fills only uniquely labeled, visible, empty editable fields in the top page. It skips unknown labels, existing values, hidden fields, custom controls and cross-origin embedded forms. It can attach a CV only to a visible uniquely labeled resume input. Filling and uploading may disclose information even before submission.
6. Review every answer, complete missing fields, eligibility questions, CAPTCHA and declarations yourself. You alone click the site's actual Submit button. **No automatic submission, external login, agreement, or CAPTCHA solving is implemented.**

The agent does not store entered application contact details or CV files on disk. Employer sites and the browser may process information after explicit fill approval. The analysis context and action audit are transient in memory. Do not commit private CVs, API tokens or real application answers.

## Tests
```powershell
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" -m unittest discover -s tests -p "test_application_agent.py" -v
```

The tests use fake form controls and verify approval, decline, destination checks, safe field filling and attachment behavior. Run the real local demo form to verify browser integration on your computer. No real employer form is submitted during testing. Notebook 10 records the tests and the implementation's scope.
