# Form-aware application agent upgrade

Install over the existing HireMatch project (Person 3 packages). Stop the app first, extract to the repository root, restart the app with the GPU Python environment, and hard-refresh.

This version does more than preparing a contact draft. It reads visible, labeled controls on the actual application page, maps supported questions to explicit facts extracted from the CV or entered by the applicant, proposes answers and exposes them for review. It accepts edits or exact dropdown choices, then fills selected empty controls only after explicit approval. It verifies that the URL and scanned controls have not changed. User-submitted information may reach the employer before final submission as sites can autosave.

## Demonstration
1. Click **Try demo form**, then **Apply — open form**. The fictional local form includes education, work experience, skills, motivation and a manual-only visa question.
2. Return to HireMatch. Click **Scan application & prepare answers**.
3. Review the actual detected questions; edit or deselect answers. The visa question stays manual.
4. Click **Fill approved answers on actual form**, confirm the destination, and watch the form populate.
5. No submission occurs.

## Actual job
Upload a CV; click Find opportunities; select Prepare application. Edit missing profile facts if needed. Apply opens the official listing, where you navigate to the actual application page and manually sign in if needed. Scan the form, review proposed answers and approve filling. Complete unsupported questions yourself and use the employer's own Submit button if you choose.

The agent uses conservative rules, not an LLM. It does not infer experience years, legal status, sensitive demographic attributes, salary, credentials, or legal declarations. Unknown controls, radio/check boxes, hidden fields, embedded frames, already-filled controls and authentication screens are not automated. A closed/stale job listing may have no form. Some sites require manual completion, and this is not a universal submission integration. No personal information is saved in Git or exported in the report.

## Automated tests
```powershell
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" -m unittest discover -s tests -p "test_form_agent.py" -v
```

Test fixtures validate factual field mapping, safe unanswered fields, dropdown restrictions and form-change checks. Run the actual browser demo on Windows for real-browser verification.
