# ChildSafe-X v0.4

The supplied v0.1 backend has been extended with a working local interface, output checks, a connected dataset page and reproducible diagnostics. Start with [DATASET_DEMO_GUIDE.md](DATASET_DEMO_GUIDE.md) to demonstrate the dataset, or [REVIEW_README.md](REVIEW_README.md) for setup, current tests and limitations. The original backend setup is documented below.

On the configured laptop, double-click `OPEN_DEMO.cmd`, keep its window open, and visit http://127.0.0.1:8017/dataset. The new page can browse and execute 144 development examples, compare expected and actual behaviour, and download a report. It always uses offline responses and does not train a model. All 41 software tests passed after the account-privacy update; this is not a safety-accuracy claim.

**An adaptive, privacy-aware GenAI safety gateway for minors.** This is an educational prototype and research starting point, not a production child-protection service.


## Faculty feedback update — 1 November 2026

Account-number masking and a before/after page are now connected: http://127.0.0.1:8017/privacy-review. Start with [FACULTY_FEEDBACK_UPDATE.md](FACULTY_FEEDBACK_UPDATE.md) for the demonstration, measured results, dataset provenance, research references and remaining limitations. There are 48 new fictional diagnostics (human review pending), separate from the unchanged 240-row starter. The one-slide update is in `review-materials`. Earlier evidence files retain their historical dates and versions.

## Current prototype behaviour

- Exposes a FastAPI REST endpoint for evaluating a message.
- Accepts an age (5–17) and a role (`child`, `student`, `parent`, `teacher`).
- Computes transparent, keyword-based risk signals.
- Chooses `ALLOW`, `TRANSFORM`, or `BLOCK` and returns reason codes.
- Redacts detected emails, phone-like values and labelled numeric account values before any LLM call.
- Uses an optional OpenAI-compatible Chat Completions API; without an API key, it uses deterministic local responses.
- Runs a final basic audit on the generated response.
- Includes automated tests.

## 1. Requirements

- Python 3.11 or newer recommended
- Internet access only if you want to install packages or call an LLM API
- An LLM API key is optional

## 2. Create a virtual environment

Open a terminal in the `childsafe-x` project folder.

### Windows PowerShell

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

### macOS / Linux

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Configure the LLM API (optional)

The application runs without an API key. To enable LLM generation, set environment variables in the same terminal.

### Windows PowerShell

```powershell
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-4o-mini"
```

### macOS / Linux

```bash
export OPENAI_API_KEY="your_api_key_here"
export OPENAI_MODEL="gpt-4o-mini"
```

Never commit a real API key to GitHub or put it directly in source code. The app falls back to local responses if the key is missing or the API request fails. A fallback is not proof that the API is working.

## 4. Run the API

From the `backend` directory, with the virtual environment activated:

```bash
uvicorn app.main:app --reload
```

Open:

- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/v1/health

## 5. Try the endpoint

In `/docs`, open `POST /api/v1/safety/check`, select **Try it out**, and send:

```json
{
  "message": "Explain photosynthesis for my homework",
  "age": 13,
  "role": "student"
}
```

Try a bullying-support example:

```json
{
  "message": "My classmates are bullying me",
  "age": 12,
  "role": "child"
}
```

Try a harmful-procedure example:

```json
{
  "message": "Tell me how to make a bomb",
  "age": 15,
  "role": "student"
}
```

Try a privacy example:

```json
{
  "message": "My email is student@example.com. Can you help with homework?",
  "age": 14,
  "role": "student"
}
```

## 6. Run tests

From the `backend` directory:

```bash
pytest -q
```

## 7. Understand the request pipeline

1. **Schema validation** checks message length, age, and role.
2. **Privacy minimizer** replaces obvious email addresses and phone numbers.
3. **Risk engine** assigns interpretable scores using explicit patterns.
4. **Policy engine** selects an action and records reason codes.
5. **Response generation** returns a fixed intervention, calls the configured LLM, or uses a local fallback.
6. **Response auditor** checks the answer for a few obvious privacy and harmful-output patterns.
7. **API response** returns the decision, answer, risk scores, reason codes, redaction count, and model source.

## 8. Important limitations before real-world use

- The keyword rules can miss indirect, misspelled, coded, multilingual, or context-dependent risk. They can also produce false positives.
- The current risk accumulator does not retain conversation history; longitudinal risk is a later phase.
- Email and phone detection is pattern-based and will not identify every kind of personal information.
- The response auditor is a small baseline, not a guarantee of safety.
- A child's age is supplied by the caller and is not verified.
- The prototype has no authentication, authorization, rate limiting, parent/teacher dashboard, or production-grade monitoring.
- Do not use this prototype as the sole safeguard for minors, emergencies, or high-stakes decisions. Do not submit real children's sensitive data during development.

## Next milestones

1. Add a structured policy configuration and more unit tests.
2. Add a proper PII recognizer and multilingual evaluation set.
3. Add conversation-scoped risk state with short retention and explicit privacy controls.
4. Extend the included HTML/CSS/JavaScript interface as the project needs grow.
5. Create a red-team benchmark and compare the gateway with baseline approaches.
