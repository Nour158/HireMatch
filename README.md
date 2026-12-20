# HireMatch

### Explainable Agentic AI Career Intelligence for AI & Business Students

![Python](https://img.shields.io/badge/Python-3.11-blue)
![PyTorch](https://img.shields.io/badge/PyTorch-Deep%20Learning-orange)
![Transformers](https://img.shields.io/badge/Transformers-NLP-yellow)
![LangGraph](https://img.shields.io/badge/LangGraph-Agentic%20AI-purple)
![Streamlit](https://img.shields.io/badge/Streamlit-Application-red)
![Status](https://img.shields.io/badge/Status-In%20Development-green)

## Overview

**HireMatch** is an intelligent career recommendation and recruitment assistance platform designed for Artificial Intelligence and Business university students and fresh graduates.

The system leverages advanced Natural Language Processing, Deep Learning, Transformer-based models, Retrieval-Augmented Generation (RAG), and Agentic AI to bridge the gap between academic qualifications and real-world labor market requirements.

Unlike traditional keyword-based recruitment systems, HireMatch aims to understand the semantic relationships between candidate qualifications and job requirements, providing explainable career recommendations, skill-gap analysis, and personalized learning roadmaps using real-world job data.

## Problem Statement

University students and fresh graduates often struggle to:

- Identify suitable jobs and internships.
- Understand current labor market requirements.
- Discover missing technical and professional skills.
- Identify career opportunities outside their academic specialization.
- Develop personalized career development plans.

Traditional recruitment platforms frequently rely on keyword matching, limiting their ability to understand semantic relationships between qualifications and job requirements.

HireMatch addresses these challenges through an integrated NLP and Agentic AI architecture.

## Project Objectives

- Develop an intelligent semantic CV–job matching engine.
- Compare traditional NLP, Deep Learning, and Transformer-based models.
- Fine-tune a Transformer model for resume–job compatibility prediction.
- Extract and normalize candidate skills and qualifications.
- Retrieve real-world job and internship opportunities.
- Identify cross-disciplinary career opportunities.
- Generate explainable compatibility assessments.
- Provide personalized skill development roadmaps.
- Implement meaningful autonomous multi-agent workflows.
- Evaluate the system using quantitative metrics and real-world testing.

## Planned Features

| Feature | Description |
|---|---|
| Intelligent CV Analysis | Extract skills, education, experience, and qualifications from resumes. |
| Semantic Job Matching | Match candidates with relevant job opportunities using contextual embeddings. |
| Live Job Retrieval | Retrieve current job advertisements through external APIs. |
| Skill-Gap Analysis | Identify missing qualifications and skills. |
| Cross-Disciplinary Matching | Discover opportunities across AI and Business domains. |
| Explainable AI | Provide evidence-based explanations for recommendations. |
| Career Roadmaps | Generate personalized skill development plans. |
| Interview Preparation | Generate job-specific interview questions. |
| Multi-Agent AI | Coordinate autonomous agents and specialized tools. |
| RAG | Retrieve relevant jobs and learning resources. |
| Interactive Dashboard | Present recommendations, analytics, and model performance. |

## Target Audience

### Artificial Intelligence Students

- AI Engineers
- Machine Learning Engineers
- Data Scientists
- Data Analysts
- NLP Engineers
- Computer Vision Engineers
- Robotics Engineers
- MLOps Engineers

### Business Students

- Business Analysts
- Financial Analysts
- Marketing Specialists
- Human Resources Specialists
- Business Development Specialists
- Operations Analysts
- Project Coordinators
- Digital Marketing Specialists

### Cross-Disciplinary Opportunities

- Business Intelligence
- Data Analytics
- AI Product Management
- Marketing Analytics
- Financial Technology
- Business Automation

## System Architecture

Candidate Resume + Job Description

↓

Data Extraction and Text Preprocessing

↓

Skill and Qualification Extraction

↓

Text Representation and Embeddings

↓

TF-IDF | Siamese LSTM | Fine-Tuned Sentence-BERT

↓

Semantic Matching and Model Evaluation

↓

Explainable Compatibility and Skill-Gap Analysis

↓

RAG and Live Job Retrieval

↓

Multi-Agent AI Orchestration

↓

Career Recommendations and Interactive Dashboard

## NLP Methodology

| Model | Purpose |
|---|---|
| TF-IDF + Cosine Similarity | Traditional NLP baseline |
| Siamese LSTM | Deep learning semantic matching |
| Pretrained Sentence-BERT | Transformer baseline |
| Fine-Tuned Sentence-BERT | Domain-specific semantic matching |
| Named Entity Recognition | Skill and qualification extraction |
| RAG | Knowledge retrieval and grounded recommendations |

All matching models will be evaluated using consistent, leakage-checked dataset splits.

## Data Sources

HireMatch is designed to combine historical datasets, occupational knowledge bases, and live job advertisements.

| Source | Purpose |
|---|---|
| Hugging Face Resume-Job Fit Dataset | Model training and evaluation |
| Hugging Face Job-Resume Matching Dataset | Compatibility and ranking experiments |
| O*NET | Occupational skills and career requirements |
| ESCO | Skill taxonomy and normalization |
| Remotive API | Current remote job advertisements |
| Jooble API | Location-based job opportunities, subject to access |
| Anonymized Student CVs | Independent real-world validation |

### Dataset Links

- https://huggingface.co/datasets/med2425/resume-job-fit-merged-v1
- https://huggingface.co/datasets/nonameee12233/job-resume-matching
- https://www.onetcenter.org/database.html
- https://esco.ec.europa.eu/
- https://remotive.com/api/remote-jobs
- https://jooble.org/api/about

Dataset provenance, licensing, label quality, and API accessibility will be verified before use. Synthetic or automatically generated labels will be distinguished from independently human-annotated data.

## Agentic AI Architecture

HireMatch incorporates a planned multi-agent architecture to support autonomous decision-making, task planning, tool utilization, multi-step execution, and agent collaboration.

| Agent | Responsibility |
|---|---|
| Supervisor Agent | Task planning, routing, and coordination |
| CV Analyst Agent | Analyze candidate qualifications |
| Job Search Agent | Retrieve relevant job opportunities |
| Skill-Gap Agent | Identify missing skills and qualifications |
| Career Planner Agent | Generate personalized learning roadmaps |
| Interview Agent | Generate job-specific interview preparation |
| Verification Agent | Validate recommendations against retrieved evidence |

### Agent Tools

- CV parsing tool
- Skill extraction tool
- Semantic matching tool
- Live job search tool
- Vector retrieval tool
- Skill-gap analysis tool
- Learning resource retrieval tool
- Recommendation verification tool

The supervisor dynamically selects appropriate tools and agents according to the user's objective.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Deep Learning | PyTorch |
| NLP | Hugging Face Transformers, Sentence Transformers, spaCy |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy |
| Vector Database | FAISS |
| Agentic AI | LangGraph, LangChain |
| External Data | REST APIs |
| Visualization | Matplotlib, Plotly |
| Application | Streamlit |
| Development | Jupyter Notebook, Google Colab, VS Code |
| Version Control | Git, GitHub |

## Repository Structure

```text
HireMatch/
├── data/
│   ├── raw/
│   ├── processed/
│   ├── live_jobs/
│   └── knowledge_base/
├── notebooks/
│   ├── 01_Data_Preparation.ipynb
│   ├── 02_Baseline_Model.ipynb
│   ├── 03_LSTM_Model.ipynb
│   ├── 04_Transformer_Model.ipynb
│   ├── 05_Model_Evaluation.ipynb
│   └── 06_Agentic_AI.ipynb
├── src/
│   ├── data_loader.py
│   ├── preprocessing.py
│   ├── cv_parser.py
│   ├── skill_extractor.py
│   ├── baseline.py
│   ├── lstm_model.py
│   ├── transformer_model.py
│   ├── matching_engine.py
│   ├── skill_gap.py
│   ├── job_api.py
│   ├── rag_engine.py
│   ├── agents.py
│   ├── tools.py
│   └── evaluation.py
├── models/
├── results/
│   ├── figures/
│   ├── metrics/
│   └── agent_logs/
├── tests/
├── assets/
├── app.py
├── config.py
├── requirements.txt
├── HireMatch_Final.ipynb
├── .env.example
├── .gitignore
└── README.md
```

## Installation

The following instructions will apply once the implementation and dependency files are available.

### Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/HireMatch.git
cd HireMatch
```

### Create a Virtual Environment

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run the Application

```bash
streamlit run app.py
```

### Run Jupyter Notebook

```bash
jupyter notebook
```

## Model Evaluation

| Component | Evaluation Metrics |
|---|---|
| Match Classification | Accuracy, Precision, Recall, F1-score |
| Job Ranking | Precision@K, Recall@K, MRR, NDCG |
| Skill Extraction | Entity-level Precision, Recall, F1-score |
| RAG | Retrieval Recall@K, MRR |
| Agentic AI | Task Success Rate, Tool-Call Accuracy |
| System Performance | Inference Time, End-to-End Latency |
| Responsible AI | Counterfactual Fairness Testing |

### Experimental Comparison

| Model | Accuracy | Precision | Recall | F1-score |
|---|---|---|---|---|
| TF-IDF | Pending | Pending | Pending | Pending |
| Siamese LSTM | Pending | Pending | Pending | Pending |
| Pretrained Sentence-BERT | Pending | Pending | Pending | Pending |
| Fine-Tuned Sentence-BERT | Pending | Pending | Pending | Pending |

Results will be updated after training and evaluation.

## Real-World Testing

The proposed validation strategy includes:

- Testing on independent, anonymized student CVs.
- Retrieving current job advertisements through live APIs.
- Evaluating AI and Business career recommendations.
- Assessing cross-disciplinary job compatibility.
- Manually reviewing recommendation relevance.
- Measuring skill-gap extraction accuracy.
- Evaluating autonomous agent execution.
- Testing robustness and system usability.

## Team Responsibilities

| Member | Role | Responsibilities |
|---|---|---|
| Member 1 | Advanced NLP Engineer | LSTM, Transformer fine-tuning, matching engine, evaluation, integration |
| Member 2 | Data and NLP Engineer | Dataset collection, preprocessing, baseline models, CV parsing, skill extraction |
| Member 3 | Agentic AI Engineer | Live APIs, RAG, multi-agent orchestration, Streamlit application |

All members contribute to implementation, testing, documentation, and final discussion preparation.

## Development Branches

| Branch | Purpose |
|---|---|
| `main` | Stable integrated project |
| `nlp-models` | Advanced NLP models and evaluation |
| `data-processing` | Dataset preparation and NLP preprocessing |
| `agentic-ai` | Agentic AI, RAG, APIs, and application |

## Development Roadmap

- [ ] Repository initialization
- [ ] Dataset collection and verification
- [ ] Exploratory data analysis
- [ ] Text preprocessing
- [ ] CV parsing
- [ ] Skill extraction
- [ ] TF-IDF baseline
- [ ] Siamese LSTM implementation
- [ ] Transformer fine-tuning
- [ ] Model comparison
- [ ] Semantic matching engine
- [ ] Skill-gap analysis
- [ ] Live job API integration
- [ ] RAG implementation
- [ ] Multi-agent AI integration
- [ ] Streamlit dashboard
- [ ] Real-world validation
- [ ] Final Jupyter Notebook
- [ ] Demonstration video
- [ ] Final submission

## Privacy and Responsible AI

HireMatch is designed as a career guidance and decision-support system, not an autonomous hiring authority.

- Personal information is anonymized before dataset processing.
- Student resumes are collected with informed consent.
- Sensitive personal characteristics are excluded from matching decisions.
- Private resumes and API credentials are not committed to GitHub.
- Recommendations are based on relevant skills and qualifications.
- Human oversight is maintained for recruitment decisions.
- Model limitations and evaluation results are documented transparently.

## Academic Information

**Institution:** Arab Academy for Science, Technology and Maritime Transport (AASTMT)

**College:** College of Artificial Intelligence

**Course:** Natural Language Processing

**Lecturer:** Dr. Hany Hanafy

**Teaching Assistant:** Eng. Belal Sameh

**Semester:** Fall 2026

**Final Submission:** December 19, 2026

## Project Deliverables

- Complete documented Jupyter Notebook with execution outputs.
- Source code and preprocessing pipeline.
- Dataset references and preparation scripts.
- Trained model weights.
- Model evaluation and experimental results.
- Agentic AI implementation.
- Functional application.
- Demonstration video.

## Project Status

Currently in development as an academic NLP final project.

---

**HireMatch — Connecting Academic Potential with Real-World Opportunities.**

## Running the Application Locally

See the [Local Installation and Usage Guide](RUN_LOCALLY.md) for setup, model artifacts, API configuration, and application instructions.
