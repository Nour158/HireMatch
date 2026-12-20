# HireMatch — international job search upgrade

This patch builds on the existing local application and form-aware agent. It
keeps the trained model, thresholds, career index, and application approval /
form review workflow unchanged. The previous UI showed only a small snapshot
pool (61 MENA + 13 Remotive in the reported run) and only six MENA destinations.

## Install
Stop the running application with Ctrl+C. Extract this ZIP into the repository
root (`D:\HireMatch`), allowing the included files to replace their older versions.
It is an incremental upgrade, not a standalone project. It assumes the prior
form-aware application patch and existing model and knowledge artifacts.

In the same PowerShell session, check that source permissions are appropriate
for your intended use, and select permitted sources:
```powershell
cd D:\HireMatch
$env:HIREMATCH_SOURCES = "mena,remotive,jobicy,arbeitnow"
# Existing APIFY_API_TOKEN is optional; MENA falls back to saved snapshots.
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" hirematch_app.py
```
Open http://127.0.0.1:8765 and press Ctrl+F5. Choose Worldwide destinations or
specific countries. "Any field" disables the predefined title-domain filter.
Optional comma-separated keywords match any whole phrase in the job title.
The UI defaults to recent 30-day postings, entry-level roles, 10 results,
and requesting a bounded feed refresh. To explore a larger pool, disable
entry-level only, clear narrow keywords, and choose up to 20 recommendations.
Select a broader age only if historical or potentially expired jobs are useful.
Never mistake "Worldwide destinations" for worldwide work authorization.

## Source contracts (checked December 2026)
| Source | Coverage | Bounded maximum per refresh | Cooldown |
|---|---|---:|---:|
| Remotive | Remote, with location restrictions | 500 | 6 hours |
| Jobicy | Recent remote jobs (7-day feed) | 200 (2 x 100) | 1 hour |
| Arbeitnow | Europe, remote and on-site | 600 (2 x 300) | 1 hour |
| Apify MENA actor | Last successful existing run | 100 | 1 hour |

These are request caps, not listing counts or guarantees. No job feed provides
every global vacancy. The default total raw cap is 1,400; the deduplicated
usable count will be lower if feeds contain fewer or duplicate posts, invalid
records, or experience API errors. Jobicy pagination waits at least 1 second
between pages. Remotive and Jobicy public listings can have publication delays.
All new feed reads are GET-only to fixed provider endpoints; no API is sent CV
text, candidate skills, or contact details. The Apify call does NOT start a new
paid Actor run. Tokens are not written to caches or notebooks. No keys are
required for the three public feeds; keep the Apify token in private environment
variables. Review terms/permissions separately before sharing any datasets or
making a public/commercial deployment.

Official documentation:
- https://github.com/remotive-com/remote-jobs-api
- https://jobicy.com/jobs-rss-feed
- https://www.arbeitnow.com/blog/job-board-api
- https://docs.apify.com/api/v2

Attribution: each listing preserves its source label and the provider-supplied
listing URL. Remotive and Jobicy links must remain attributed. The application
agent can open such a listing; the user may need to navigate to the actual
employer form before scanning. The upgrade does not add automatic submission.

## Search semantics
The app deduplicates all enabled sources, then locally applies location,
posting age, title keywords, junior/senior signals and target field. It uses
frozen SBERT to rank the eligible candidate pool, not as proof of employment
eligibility. Broad regional and unclear locations can be included explicitly.
Worldwide means you are willing to consider destinations in any country, not
that all jobs can be performed from your home country. Unknown posting dates
are excluded under a finite posting-age limit by default. "Any age" permits
historical listing exploration without a freshness claim. The result view
shows per-provider received/usable counts and filtering-stage totals.
The first refresh may take longer. A persistent cooldown prevents a new network
request on each search; when refresh fails, the previous local snapshot is
kept. No new listings are fabricated. A retrieval timestamp is not a posting
timestamp nor proof a listing remains open. Verify each original listing.

## Test
```powershell
& "D:\AI_Cache\hirematch-sbert\Scripts\python.exe" -m unittest discover -s tests -p "test_global_search.py" -v
```
Offline fixture tests passed for this patch and the prior local application tests
(58 total in the assembled test environment). Real provider responses, model
runtime on your Windows PC, and external application forms require local
verification. Run notebook 12 to record your actual feed retrieval counts and
freshness; it defaults to local snapshots. Set REFRESH=True and run only if you
have approved the sources. Do not commit cached ads or personal data.
