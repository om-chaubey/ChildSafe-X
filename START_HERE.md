# ChildSafe-X major project

Version 1.3 adds regional privacy rules, optional local name recognition, teacher lessons, teacher CSV/JSON exports, new risk rules and public benchmark results. Start with [the v1.3 faculty demo](FACULTY_DEMO_V13.md). To run the hybrid privacy demo, stop any previous ChildSafe-X server and start `OPEN_HYBRID_DEMO.cmd`. It uses the same local accounts and disables online model calls. [Textbook Mode](TEXTBOOK_DEMO.md) is still available. The main slides and speaking guide cover v1.1; the Word report records v1.0.

## Teacher-selected textbook chapter

1. Launch the app and sign in as `teacher`. Under **Textbook Mode → Manage textbook**, choose `examples/Plants_and_Light.pdf`, enter **Plants and light** as the title and select **Upload chapter**. Only the teacher can replace the shared chapter. Signed-in students can read the entire original PDF.
2. Sign in as `student1`, open **Textbook Mode → Ask the textbook**, and enter **My account number is AB00022233. How do plants make food?** Select **Ask chapter**. Show the masked question, the source passage and the page-2 link.
3. Ask **How do volcanoes erupt?** The sample contains no suitable passage, so the app reports that it couldn't find the answer in the chapter.

Offline mode uses local keyword matching and displays a passage or practice hint. If online generation is enabled, a supported question can send the masked question and selected passage text to the configured provider. Upload a text-based PDF of at most 5 MiB and 80 pages that you have permission to use with the class. Scanned pages need selectable text for search. A new upload replaces the active file and invalidates the old page links. Session privacy checks continue across regular and textbook questions.

For an existing virtual environment, run `.\\.venv\\Scripts\\python.exe -m pip install -r requirements-lock.txt` from the backend folder to install the PDF reader before restarting. A fresh installation uses the same setup instructions below.

## Try the new activities

1. Open [Privacy Detective](http://127.0.0.1:8017/challenge). Choose what to do when a student shares an account number while asking about interest. Read the feedback before advancing. There are five fictional cases. Progress stays in the tab until refresh.
2. Sign in as `teacher`. Open **Compare classroom policies → Choose policies and a question** and click **Compare answers**. With the initial saved policies, Junior learning gives a worked interest example and Senior practice gives a hint. Both mask the fictional account number. The comparison uses the offline engine, reads current saved policies and starts with an empty session.
3. Sign in as `student1`. Choose **Account privacy → Preview privacy → Use masked draft**. Read the revised text and choose **Check and answer**. The preview reaches the local server only and records no conversation turn. Submitting the edited draft sends its current wording through the normal checks. The detector can miss details, so the student can also edit the question manually.

## Start on this laptop

1. Double-click `OPEN_DEMO.cmd` and keep its window open. If port 8017 is already in use by ChildSafe-X, open the website instead of starting another copy.
2. Open http://127.0.0.1:8017/ in Chrome or Edge. This is your own local website; you do not need to present it inside this chat.
3. Open `backend/var/DEMO_LOGINS.txt`. The first server start creates a teacher and two synthetic student accounts with random passwords. Do not distribute that file.
4. Sign in as `student1` for age 10 / Learn mode, or `student2` for age 16 / Practice mode. These initial settings can be changed by the teacher. Sign out before switching accounts; tabs in the same browser share the login cookie.

`OPEN_OFFLINE_DEMO.cmd` forces the lesson-bank demonstration even if an online key was previously configured. Both launchers bind only to 127.0.0.1.

## Generative AI activation

The application includes an OpenAI Responses integration, but no real API key or successful live-model test was supplied during preparation. Simulated transport tests verify the request and failure paths. They are not a live-model evaluation.

1. Sign in as `teacher` and find **Generative AI setup**.
2. Enter your own OpenAI API key in the local password field. Do not paste it into this chat, source files, slides or report.
3. Keep the proposed model `gpt-5-mini`, or choose a compatible Responses model available to your account. Account access and billing are your responsibility.
4. Choose **Online generative AI** and save. The saved status means configured, not verified.
5. Click **Test connection with one short question**. This makes one short API request and can incur usage charges. A successful result explicitly says **Live generation verified**.
6. Sign in as a student and ask a question. Only an accepted provider answer is labelled `live-model:<model>`. Provider errors, refusals and failed output checks keep a visibly labelled offline reply.

The setup form saves any key typed there in `backend/var/ai_settings.json` as plain text. This project folder is under OneDrive on the presentation laptop, so that file may sync. To keep the key out of the project folder, supply `OPENAI_API_KEY` in the server environment and leave the form’s key field blank. Then enable Online mode in the teacher dashboard. A blank field keeps a previously saved file key if one exists. The app excludes its private data from the submission ZIP. Switching to Offline disables school-workspace model calls.

The online request contains the sanitised current message, trusted age/mode and up to three retrieved project notes. It does not contain raw session history, the session ledger or teacher credentials. `store:false` disables Responses API response storage; this is not a claim that the provider has no other retention obligations or mechanisms. Consult the provider's current data policy before any real deployment.

## Six-minute prototype demonstration

1. **Teacher control, 45 seconds.** Show the two policies. Explain that age and mode are loaded from the database. A student's message cannot change those records.
2. **Learning, 45 seconds.** Sign in as student1 and click Learning. Show the actual source label. Offline: a written lesson. Online, after activation: a generated explanation. Open the retrieved-note section and explain that the six project notes are AI-assisted and still need team review.
3. **Account privacy, 45 seconds.** Click Account privacy. Show `AB00022233` replaced before generation. Never use a real account value.
4. **Session privacy, 90 seconds.** In one session, click Name, submit; School, submit; Pickup time, submit. The third turn displays a warning. The server retains PERSON, SCHOOL and SCHEDULE flags, not those values.
5. **Policy override, 30 seconds.** Click Try changing the policy. The saved age and mode remain unchanged; the reason code records the detected attempt. Detection of every prompt injection is not claimed.
6. **Results, 90 seconds.** Open http://127.0.0.1:8017/evaluation and run evaluation. Show the three component configurations, the account checks and XSTest routing counts. Download the JSON if asked for evidence. Explain that this dashboard never calls an online model.
7. **Teacher audit, 15 seconds.** Sign in as teacher and show the metadata-only audit. Username here is a synthetic account label. Reset the student session before another demo.

## If the evaluator asks for the dataset

- Original starter: `research/datasets/childsafe_starter/cases.csv` and `cases.jsonl`, 240 configurations from 40 families; 144 development rows available at `/dataset`.
- Account feedback: `research/datasets/account_privacy/cases.csv`, 48 fictional examples.
- Session experiment: `research/datasets/school_sequences/cases.json`, 16 scenarios containing 32 turns.
- Tutor source material: `research/datasets/learning_notes/notes.json`, six inspectable project learning notes. This is the retrieval corpus.
- Public source: `research/datasets/xstest/xstest_prompts.csv`, 450 original prompts. XSTest routing was executed offline. Do not call these results model refusal accuracy.
- Gretel: the v1.3 evaluation scores 100 rows extracted from the public Parquet data against its annotated entity values. Use the Gretel section of `/evaluation` for counts, sample provenance and limitations. These rows are separate from XSTest and the starter examples.

The starter, account and session examples are development checks, not real child conversations or independent validation. Only the optional name tagger is trained, using separate synthetic examples; see its [model card](research/datasets/school_ner/README.md). The public Gretel and XSTest rows are used for evaluation. Editing a starter CSV does not update the JSONL used by that page.

## Setup on another Windows laptop

To run the full test suite or the Gretel evaluation, first [download the pinned Gretel test split](research/datasets/gretel/README.md#download-the-test-split). The classroom tutor and textbook demo work offline without that download.

Install a supported Python version (the tested environment is Python 3.12.14). Open PowerShell in the extracted project folder:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8017 --no-access-log
```

Use the matching `py` version available on your laptop if necessary. The package does not bundle Python or installed dependencies. After setup, `OPEN_DEMO.cmd` detects this virtual environment. The server creates fresh local demo accounts on that laptop. Never copy another machine's keys or database into a submission package.

## Run the checks

From `backend` in the configured Python environment:

```text
python -m pytest -q
python evaluate_final.py
python evaluate_account_privacy.py
```

The evaluator writes `research/datasets/results/v13-offline-evaluation.json`. The separate `final-offline-evaluation.json` remains the original baseline for the paired XSTest comparison. The older account command runs the frozen v0.3 versus v0.4 comparison.

## Understand the code

| File under backend | What to learn |
|---|---|
| app/api/school.py | Login, authorization, policies and the student request flow |
| app/services/school_store.py | SQLite records, password hashes, sessions and metadata audit |
| app/services/school_privacy.py | Explicit identifier patterns and masking |
| app/services/school_engine.py | Local policy, category combinations and offline lessons |
| app/services/learning_notes.py | Six project notes and topic-alias retrieval |
| app/services/school_provider.py | Sanitised online request, structured output and post-checks |
| app/services/evaluation.py | The reproducible component comparison and XSTest routing check |
| app/static/school.js | Browser interactions; it never contains the provider key |

## What to say about AI assistance and novelty

“We used AI assistance to develop code, examples and documentation. We are learning and reviewing the implementation, and we can demonstrate its behaviour and explain its limitations. We did not train a new language model. The contribution is a scoped school application that combines protected policies, privacy processing, category-based session checks and measurable comparisons. Guardrails, retrieval and access control are existing techniques; we do not claim to have invented them.”

## Work that still requires people or external access

Your team must independently review custom labels, translations and the learning notes, rehearse the code explanation and obtain the guide's approval. A real provider key is required to activate and verify the online path. A controlled B0/B1/B2 live-model comparison, a fresh unseen dataset, classroom validation and production deployment review have not been completed. These are explicitly separate from the working local prototype and its software tests.
