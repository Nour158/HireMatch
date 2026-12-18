## 11. Egyptian Job Dataset — Wuzzuf

Source: https://www.kaggle.com/omarhanyy/wuzzuf-jobs

Location: `data/raw/egypt_wuzzuf/Wuzzuf_Jobs.csv`

- Total advertisements: 4,380
- Duplicate rows: 3
- Missing values: 0
- Columns: Title, Company, Location, Type, Level, YearsExp, Country, Skills

The Country column mixes countries and Egyptian governorates and requires normalization.

Purpose: Egyptian labor market analysis, local career recommendations, skill extraction and regional evaluation.

## 12. Middle Eastern Job Dataset — ArabJobs

Source: https://github.com/drelhaj/ArabJobs

Location: `data/raw/mena_arabjobs/ArabJobs.csv`

Total advertisements: 8,546

Country distribution:
- Egypt: 3,598
- UAE: 1,947
- Saudi Arabia: 1,854
- Jordan: 1,147

Data quality:
- Duplicate rows: 26
- Missing raw salary values: 5,281

Purpose: Arabic NLP evaluation, regional job matching, skill extraction and labor market analysis.

Gender must not influence candidate compatibility scores.

Evaluate a multilingual Sentence-BERT model for Arabic and English matching.

Both Wuzzuf and ArabJobs are historical job advertisement datasets, not independently labeled CV-job compatibility datasets or verified currently open vacancies.

## 13. Dynamic MENA Job API

Provider: Apify

Actor: alfhar/mena-jobs-scraper

Source: https://apify.com/alfhar/mena-jobs-scraper

Snapshot files:
- data/live_jobs/mena/mena_jobs_snapshot.json
- data/live_jobs/mena/mena_jobs_snapshot.csv

Configuration:
- config/mena_scraper_input.json

Verified results:
- 61 job listings
- 11 represented companies
- 61 non-empty job descriptions
- 5 AI and Data title matches
- 36 Business title matches
- 3 internship title matches
- 0 Robotics and Automation title matches

Search categories may overlap.

Configured countries: Egypt, UAE, Saudi Arabia, Kuwait, Jordan and Qatar.

Source platforms: Greenhouse, Ashby, Lever and Recruitee.

Limitations:
- No explicit Egyptian locations appeared in the initial output.
- No robotics vacancies were identified through title matching.
- Several positions require senior-level experience.
- Some listings have geographic restrictions.
- The initial run did not apply a posting-age filter.
- Apify uses pay-per-event pricing.

Person 3 must implement authenticated API retrieval, caching, cost limits, freshness checks, geographic eligibility, deduplication and expanded Egyptian and robotics employer coverage.

API tokens must remain in private environment variables and must never be committed to GitHub.

## 14. Final Handover Status

Person 1 has completed NLP architecture implementation, 21 passing unit tests, data acquisition, structural inspection and initial dynamic job retrieval.

Person 2 is responsible for licensing and provenance verification, preprocessing, EDA, model training, multilingual evaluation, regional testing and saving all trained model artifacts.

Person 3 is responsible for Agentic AI, RAG, dynamic API integration and the final application.

Actual model performance has not yet been measured on the collected datasets.