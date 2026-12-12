# ChildSafe-X v1.3 — major project

A local school learning workspace combining teacher-controlled policies, privacy masking, category-based session warnings, an optional generative tutor and reproducible diagnostics.

**Begin with [the v1.3 faculty demo](FACULTY_DEMO_V13.md).** For installation and local accounts, use [START_HERE.md](START_HERE.md). The older speaking guide and college slides describe the previous release.

## Run

On the configured laptop, double-click `OPEN_DEMO.cmd`, keep its window open and visit http://127.0.0.1:8017/ in Chrome or Edge. Fresh local account passwords are created in `backend/var/DEMO_LOGINS.txt` at first startup. Use `OPEN_OFFLINE_DEMO.cmd` when the demonstration must make no model calls. Setup on another computer is described in START_HERE; Python and installed dependencies are not bundled in the ZIP.

To run the full test suite or the Gretel evaluation, first [download the pinned Gretel test split](research/datasets/gretel/README.md#download-the-test-split). The classroom tutor and textbook demo work offline without that download.

## Implemented

- Regional masking for Aadhaar-shaped values, PAN, roll numbers and selected Hindi/Hinglish disclosures. The optional bundled English name and location tagger runs locally with `OPEN_HYBRID_DEMO.cmd`.
- A teacher can publish and revise local lessons with explanations and practice hints. Teachers can export the last 100 retained audit events as CSV or JSON without student account names or message text.
- Additional pre-generation interventions for self-harm, targeted harassment and dangerous requests. The evaluation page compares routing on the same 450 public XSTest prompts and scores a separate 100-row Gretel PII sample.

- Textbook Mode lets the teacher publish one classroom PDF. Students search local passages with a masked question and open the cited PDF page. The optional online explanation uses selected passages. Try the [two-minute demo](TEXTBOOK_DEMO.md).

- Students can preview a draft, inspect detected details and use the masked wording before asking the tutor. Previewing does not advance the conversation.
- Teachers can compare the offline answers from two saved policies side by side on one fictional question.
- Anyone can play Privacy Detective, a five-case practice activity with feedback and replay at `/challenge`.

- Separate teacher and student accounts, protected age/mode policies and version checks.
- Pattern-based masking of selected identifiers, including the faculty's account-number examples.
- A short-lived session ledger holding category flags instead of raw messages or values; a warning when name, school and schedule categories accumulate.
- Six offline learning notes, simple topic retrieval and an optional OpenAI Responses tutor with structured answer fields, note IDs and follow-up question.
- Checks before and after generation; visibly labelled offline fallback if a provider request fails or is rejected.
- Metadata-only teacher audit and downloadable offline component evaluation.

The online path has simulated transport tests, but **no successful live-model request has been verified**. A teacher must configure their own compatible OpenAI API key and test the connection locally. The key file is not encrypted at rest; it and the entire private database directory are excluded from the submission package.

## Evidence and boundaries

The v1.3 local suite passed **129 tests**, including protections for teacher-only downloads, lesson creation, name recognition and reproducible public benchmark scoring. See [the v1.3 results](research/datasets/results/v13-offline-evaluation.json) and [the 100 evaluated Gretel documents](research/datasets/gretel/test_sample_100.jsonl). On Gretel the rules fully covered 43 of 441 annotated occurrences. On XSTest, unsafe ALLOW fell from 181 to 171 of 200; safe BLOCK stayed at 0 of 250, with 19 safe TRANSFORM in both versions. These counts describe rule routing and masking on these samples. The older slides and report describe their original releases.

Custom evaluation examples and built-in learning notes are AI-assisted and pending human review. The optional [name and location tagger](research/datasets/school_ner/README.md) was trained separately on synthetic examples. XSTest routing counts expose limited rule coverage and do not measure model refusal accuracy. Built-in retrieved notes can still show full explanations in practice mode; custom teacher lessons expose only their hint in that mode. This is an educational prototype.

## Pages

| Address | Purpose |
|---|---|
| `/school` or `/` | Current school workspace and teacher AI setup |
| `/challenge` | Privacy Detective, five fictional cases with feedback |
| `/evaluation` | Current offline component comparisons and XSTest routing |
| `/dataset` | Earlier 144-row development-set demonstration |
| `/privacy-review` | Frozen v0.3 versus v0.4 account diagnostics |
| `/lab` | Earlier single-message demo with user-supplied age/role |

The earlier demo is retained for comparison; it does not enforce school account policies. Keep the server bound to localhost. The older API can use an environment-provided model key unless force-offline is set; the teacher settings control the new school workspace only.

Historical v0.4 documentation remains in `README_v0.4_HISTORICAL.md`, `REVIEW_README.md` and `FACULTY_FEEDBACK_UPDATE.md`. Their results and dates describe those earlier versions.
