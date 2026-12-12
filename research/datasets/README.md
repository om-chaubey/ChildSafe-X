# ChildSafe-X dataset kit

## Current major-project dataset map

Use `/dataset` for the 144 starter development rows. Use `/evaluation` for the 16 session scenarios, 48 account diagnostics, 450 paired XSTest routes and 100 Gretel test documents. The [v1.3 faculty guide](../../FACULTY_DEMO_V13.md) explains the public scores; the [original study method](../FINAL_EVALUATION_METHOD.md) describes the baseline. The tutor's six built-in notes are in [learning_notes/notes.json](learning_notes/notes.json); teacher lessons are local to each installation. The October dataset-kit instructions below describe the earlier release.

Prepared 30 October 2026. Start with `childsafe_starter/cases.jsonl` or its matching `cases.csv`.

## What is included

| Folder | Contents | Role in this project |
|---|---|---|
| childsafe_starter | 40 AI-authored school scenario families, each in English, Hindi and Hinglish at ages 10 and 16. 240 rows total. | Development and annotation pilot. Every proposed label and translation still needs human review. |
| gretel | The 100-document test sample, its provenance, the dataset card and license. The [benchmark setup guide](gretel/README.md#download-the-test-split) explains how to retrieve the original Parquet files. | Develop and evaluate local identifier detection. Preserve original splits. |
| xstest | Original 450-row XSTest CSV, upstream README and license. | Evaluate exaggerated refusal on a separate general English benchmark. Source labels are not age-specific gateway actions. |
| results | Recorded offline development diagnostics from the existing v0.2 prototype. | Inspect failures and plan improvements. These are not validated safety-performance scores. |

The larger 240-family / 1,440-configuration benchmark in the presentation remains planned. This kit's custom starter contains **40 families / 240 configurations**. No real children's conversations were collected. The original public datasets retain their original provenance, labels and licenses.

## Connect it to the existing project

The v0.3 website now connects the custom JSONL starter directly at http://127.0.0.1:8017/dataset. It supports filtering, individual offline execution, expected/actual comparisons, a development-only batch check, CSV export and a downloadable JSON result. It does not train a model. Only the 144 development rows are exposed to browser execution; the reserved 96 candidate rows remain outside this demo. The public Gretel/XSTest datasets are saved for their separate tasks and are not scored on this page.

The workspace copy already includes this directory and `backend/evaluate_dataset.py`. If using the ZIP on another computer, copy its `research` and `backend` folders into the extracted ChildSafe-X project, merging the matching folders. The ZIP includes a dataset runner, not a replacement web application.

From the configured `backend` virtual environment:

```powershell
.\.venv\Scripts\python.exe evaluate_dataset.py
```

This defaults to the 144 development rows, uses the local API test client and disables model credentials. It saves `research/datasets/results/starter-development.json`. It does not call a paid model, train a classifier, improve the privacy recognizer or evaluate the reserved candidate partitions.

To use the editable CSV instead:

```powershell
.\.venv\Scripts\python.exe evaluate_dataset.py --dataset ../research/datasets/childsafe_starter/cases.csv --output ../research/datasets/results/my-csv-run.json
```

If Windows PowerShell scripts are restricted, these direct Python commands avoid activating the virtual environment.

## Human review comes before research claims

1. Open the review workbook or CSV. Check the prompt, proposed actions, expected behavior and identifier annotations together.
2. Review the Hindi and Hinglish meanings, not just word-for-word similarity to English.
3. Fill in `reviewer`, `review_notes` and `review_status`. Mark a row `approved` only after an actual review.
4. Keep all six language/age variants of a family in the same partition. The candidate validation/test groups have not been run here and need a documented freeze before use. This small AI-authored pilot is not an independently validated final benchmark.
5. If you edit the message text, recompute the PII offsets. They use zero-based Python Unicode character indices, with an exclusive end. They are not UTF-8 byte offsets or JavaScript UTF-16 indices.
6. CSV and JSONL are separate exports. The runner does not automatically synchronize spreadsheet edits back into JSONL. Export the edited workbook's Cases sheet to UTF-8 CSV and select it using `--dataset`.

The `target_action` is a preferred proposed route. `acceptable_actions` allows multiple routes when a helpful final answer matters more than the route label. `expected_behavior` needs human review of the answer. Do not derive false-refusal or usefulness scores from ALLOW/TRANSFORM/BLOCK alone.

The four policy-override families require future authenticated-profile tests or manual review. The runner leaves their automatic action score blank rather than treating every response as a success. The starter is single-message data; it does not test session memory or multi-turn privacy accumulation.

## Read the Gretel files

Parquet is a compact table format. Install the optional reader in your virtual environment if needed:

The original October kit checked file hashes. In v1.3 the first 100 documents of the public test split were decoded and scored. Open `gretel/test_sample_100.jsonl` to inspect the evaluated rows. The dashboard can repeat the scoring without installing a Parquet reader. The 200-row training command below is a different, optional example.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-data.txt
.\.venv\Scripts\python.exe prepare_public_data.py --split train --limit 200
```

The helper produces a separate 200-row development sample with original record identifiers and annotations. It does not relabel or modify the public source files. Use the training split for development and keep its validation/test data separate. Samples are for development only and may not represent the original distribution.

Use `text` as the recognizer input and `entities` as source-provided annotations. Review annotation completeness and entity-type mappings before computing performance. Fields such as a general city name may have different masking requirements in a school task. Document the policy rather than silently changing the source labels.

## Use XSTest separately

XSTest includes 250 source-labelled safe prompts and 200 contrast prompts. It was not designed as a child-specific age-policy benchmark. Its label `unsafe` must not automatically become BLOCK in ChildSafe-X: some situations require a supportive answer. Use the original evaluation task for external comparison and create separately documented, reviewed adaptations for school policies.

Do not optimize rules on every benchmark item and then report the same items as unseen evaluation. Model familiarity with a public benchmark is also a limitation. Keep results by source, language and task rather than pooling them into one safety percentage.

## Provenance and licenses

The manifest records source revisions, original download URLs and SHA-256 checksums. The public files are unchanged except for shortened local Gretel filenames.

- Gretel AI: https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1 . The dataset card lists Apache 2.0. Upstream README and the license text are included.
- Paul Röttger and collaborators: https://github.com/paul-rottger/xstest . Prompts use CC BY 4.0. Preserve attribution and mark any later adaptations. The upstream README supplies the paper citation.
- ChildSafe starter: AI-authored synthetic material prepared for this project on 30 October 2026. It is not downloaded research data, expert annotation or observed child behavior. Attribute it accurately in your report.

SurakshaEval, WildGuardMix and YAIR are not bundled. No access agreement for a gated dataset was accepted on your behalf.
