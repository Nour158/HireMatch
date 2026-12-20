# Running HireMatch Locally

HireMatch is an NLP-powered career assistant that combines fine-tuned SBERT,
career knowledge retrieval, international job discovery, and human-in-the-loop
application automation.

## 1. Requirements

- Windows 10 or 11
- Python 3.12 for the application and SBERT
- Python 3.13 for the TensorFlow training notebooks
- Git
- Microsoft Edge or Google Chrome
- Internet connection for job API retrieval
- NVIDIA GPU recommended, but CPU inference is supported

No Node.js, Streamlit, Flask, or cloud deployment is required.

## 2. Clone the repository

```powershell
git clone https://github.com/Nour158/HireMatch.git
cd HireMatch
```

## 3. Create the application environment

For a new installation:

```powershell
py -3.12 -m venv .venv-app

$python = ".\.venv-app\Scripts\python.exe"

& $python -m pip install --upgrade pip

& $python -m pip install torch --index-url https://download.pytorch.org/whl/cpu

& $python -m pip install sentence-transformers numpy pandas scikit-learn pypdf python-docx playwright pytest reportlab ipykernel
```

The example above installs CPU-compatible PyTorch.
Users with a compatible NVIDIA GPU may use a CUDA-enabled PyTorch environment.

If Edge or Chrome cannot be launched, install the Playwright browser:

```powershell
& $python -m playwright install chromium
```

## 4. Prepare the required model artifacts

The GitHub repository does not contain all trained weights and processed datasets.

Obtain the authorized project artifacts or reproduce them using the project notebooks.

Required files and directories:

```text
HireMatch/
├── models/
│   ├── hirematch_sbert_final/
│   └── sbert_finetuned_thresholds.json
├── data/
│   └── processed/
│       ├── career_knowledge.jsonl
│       └── skill_vocabulary.json
├── notebooks/
├── src/
├── web/
└── hirematch_app.py
```

The entire fine-tuned SBERT model directory is required, including model
weights, configuration, tokenizer and pooling files.

Run the following notebooks when artifacts need to be regenerated:

1. Notebook 02: Data preprocessing and BiLSTM
2. Notebook 04: SBERT training and evaluation
3. Notebook 05: Career knowledge base preparation
4. Notebook 07: Career retrieval index preparation

Review dataset permissions before processing or redistributing data
and trained artifacts. See DATA_SOURCES.md.

Prepare the pretrained retrieval encoder in the local cache:

```powershell
& $python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"
```

The career vector index can be generated from the prepared career knowledge
records during application initialization.

## 5. Configure job sources

The available sources are:

- Remotive: international remote jobs
- Jobicy: international remote jobs
- Arbeitnow: European and international opportunities
- Apify: MENA job scraper results

Enable sources that are permitted for your intended use:

```powershell
$env:HIREMATCH_SOURCES = "remotive,jobicy,arbeitnow"
```

To include the MENA source:

```powershell
$env:HIREMATCH_SOURCES = "mena,remotive,jobicy,arbeitnow"
```

An Apify token is optional when using saved MENA snapshots.

To authenticate privately:

```powershell
$env:APIFY_API_TOKEN = [System.Net.NetworkCredential]::new("", (Read-Host "Enter Apify token" -AsSecureString)).Password
```

Never commit API tokens, private CVs or restricted datasets to GitHub.

The application retrieves the latest successful Apify run and does not
automatically start a paid scraper run.

## 6. Start the application

From the repository root:

```powershell
& $python hirematch_app.py
```

For the original development machine, the existing environment can be used:

```powershell
cd D:\HireMatch

& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" hirematch_app.py
```

Open the following address:

http://127.0.0.1:8765

The first search may take longer while the models and job feeds are loaded.

Press Ctrl+C in the terminal to stop the application.

## 7. Find job opportunities

1. Upload a PDF, DOCX or TXT CV, or enter your profile.
2. Select your target career field.
3. Choose specific countries or Worldwide.
4. Configure posting age and experience filters.
5. Enable international job feed refresh if desired.
6. Click Find opportunities.
7. Review ranked jobs, career evidence and skill recommendations.

Worldwide search does not guarantee that every listing is available
in every country or that the candidate meets work authorization requirements.

## 8. Use the Application Agent

For a safe demonstration, start with the built-in demo application form.

For a real job:

1. Select Prepare application.
2. Review and edit the candidate information.
3. Enable CV attachment if desired.
4. Click Apply - open form.
5. Navigate to the employer's actual application form.
6. Return to HireMatch and click Scan application & prepare answers.
7. Review the proposed answers.
8. Click Fill approved answers on actual form.
9. Review the completed employer form.
10. Manually submit the application if you wish to proceed.

The agent does not independently submit applications, bypass CAPTCHA,
invent qualifications, or answer unsupported legal declarations.

## 9. Test the application

```powershell
& $python -m pytest tests/test_application_agent.py tests/test_cv_contacts.py tests/test_form_agent.py tests/test_global_search.py tests/test_person3_agent.py tests/test_person3_app.py tests/test_person3_models.py tests/test_rag_engine.py -v
```

The Person 3 application test suite passed 58 tests on the development machine.

TensorFlow-related training tests should be run in their separate
Python 3.13 environment.

## 10. Troubleshooting

| Problem | Solution |
|---|---|
| Model artifacts missing | Restore authorized artifacts or run the model preparation notebooks. |
| Retrieval model unavailable | Download the pretrained MiniLM encoder into the local model cache. |
| No jobs found | Expand location, posting age and experience filters. |
| API connection failed | Verify the internet connection and API configuration. |
| No application fields detected | Open the actual employer application form and scan again. |
| Browser cannot open | Install Playwright and Edge, Chrome or Chromium. |
| Active application session error | Close application assistance. Restart the server if necessary. |
| Old frontend displayed | Hard refresh using Ctrl+F5. |
| Scanned PDF cannot be read | Use a text-based PDF, DOCX or plain text profile. |

## 11. Privacy and limitations

HireMatch performs model inference locally and does not send CV text
to job discovery APIs. Approved browser filling and CV attachment can
share information with an employer before final submission.

The application is an academic prototype intended for local use.
Do not expose the local HTTP server to a public network.

Job feeds have finite coverage, may contain expired listings, and
are not exhaustive representations of the global job market.

The NLP compatibility score is semantic relevance, not a hiring
probability or confirmation of eligibility.

Final application submission remains under the user's control.
