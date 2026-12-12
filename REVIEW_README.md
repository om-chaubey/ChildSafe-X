> Current version: v0.4.0 (1 November 2026). See [FACULTY_FEEDBACK_UPDATE.md](FACULTY_FEEDBACK_UPDATE.md) for the account-number improvement and 41 passing tests. The v0.3 notes below document the earlier integration.

# ChildSafe-X v0.3 - college demonstration with connected dataset

This version extends the supplied v0.1 backend. The original uploaded ZIP is unchanged.

## New: dataset connected to the website

Open http://127.0.0.1:8017/dataset or click **Dataset** on the main page. Filter the development examples by language, age and category, then click **Ask this example** to see the current gateway's response beside the proposed expectations. **Run 144 development examples** checks the full development partition, independently of the filters. You can download the development CSV and the result report.

This screen always uses offline responses through the same masking, risk, policy and output-check pipeline as the main demo. It does not train a model or change model credentials. It exposes 144 development rows from the 240-row starter; the other 96 candidate validation/test rows cannot be viewed or run through this screen. Gretel and XSTest remain separate data sources and are not included in these scores. The original dataset and pending-review labels are unchanged.

All 25 software tests passed after this integration. The browser walkthrough verified filtering, an individual privacy example, a visible name-masking failure, all 144 development checks, and inspection of a result from the report. Read `DATASET_DEMO_GUIDE.md` for the short college walkthrough.

## Added for the review

- A local browser interface served by FastAPI, with age/profile selection and three sample prompts.
- Visible response-source labels, reason codes, redaction count and sanitized-message preview.
- An output rule for selected unnecessary requests for personal information.
- A narrower urgency rule so ordinary homework time pressure does not trigger a crisis message.
- Eight integration/regression tests in addition to the seven supplied checks.
- Ten synthetic diagnostic cases and an offline result recorder.

## Run on this computer

For a double-click start, use `OPEN_DEMO.cmd`, keep its window open, and open http://127.0.0.1:8017/ in your browser. If the page already says "Local API connected", an existing instance is running and you do not need to start another. This launcher uses the same configured Python environments as the PowerShell launcher and disables online model credentials.

Run `Start-ChildSafe-X.ps1` in PowerShell, then open http://127.0.0.1:8017.
The launcher explicitly disables provider credentials for the demonstration. If Windows prevents PowerShell scripts, use the manual commands below in an already configured environment; do not change security settings just for the demo.

## Run after copying to another computer

Install Python 3.12 (the verified run used 3.12.14). Open PowerShell in the extracted project folder. Use these commands once; dependency installation requires internet:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

Then, from `backend`, start the offline demonstration:

```powershell
$env:OPENAI_API_KEY = ''
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8017 --no-access-log
```

The main demo needs no internet after dependencies are installed. `/docs` may load documentation assets from a CDN, so use the main interface for the offline presentation.

## Reproduce checks

From `backend` in the configured environment:

```text
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe evaluate_demo.py
```

The tests disable real API credentials. Provider-error tests use a simulated transport, not a paid API call. The diagnostic runner writes `research/benchmark/demo-results.json` using only the synthetic cases inside the script.

## What the demo proves

It demonstrates request flow, selected deterministic rule actions, email/phone masking, response-source transparency and tested fallback paths. A generic offline response does not prove educational usefulness. A few passing checks do not establish child-safety accuracy.

The two output protections remain simple patterns. Names, school names and addresses are not generally masked. Hindi/Hinglish risk coverage is not implemented. Age and role are self-declared, and there is no authentication, persistent conversation memory or production monitoring.

The proposed 240-family multilingual benchmark and B0/B1/full-system comparisons in the presentation remain future evaluation work.

## Presentation and evidence

Use `presentation/ChildSafe-X_Reviewed_Presentation.pptx` for the college review. Its 14 slides retain the supplied college format and include speaker notes. The accompanying English guide contains the 13-minute script, emphasis points, suggested team handovers, demonstration steps and 18 viva answers. The reviewed deck clarifies the planned age profiles and next-stage scope. `research/ADVANCED_ROADMAP.md` describes proposed extensions; those features are not implemented in v0.2.

The recorded environment is pinned in `backend/requirements-lock.txt`. The college submission included screenshots and a test summary. The public repository includes the original diagnostic inputs and outputs in `research/benchmark/demo-results.json`. All demonstration personal details are synthetic. Python and third-party dependencies are not bundled in this ZIP.

## Dataset kit added on 30 October

`research/datasets/README.md` explains the custom 40-family / 240-row starter and the separate public Gretel and XSTest files. The custom labels await human review. Run `backend/evaluate_dataset.py` for offline development diagnostics. Adding a dataset does not train or improve the current rule-based model automatically.

## Documentation used

- https://fastapi.tiangolo.com/tutorial/static-files/
- https://fastapi.tiangolo.com/advanced/custom-response/
