# Account privacy diagnostics v0.1

48 AI-authored fictional examples created on 1 November 2026 for ChildSafe-X v0.4. No real account records and no bank-validity claim. Every label and translation is pending independent human review. This dataset does not come from XSTest, Gretel or a research paper.

Files:
- `cases.jsonl`: application input, 32 development + 16 evaluation-replay rows.
- `cases.csv`: UTF-8 BOM export for spreadsheet/manual inspection; changes do not sync to JSONL.
- `baseline_v03.py`: frozen privacy module copied before changes; used only for comparison.
- `manifest.json`: creation metadata and JSONL SHA-256.
- `comparison.json`: recorded outputs, split counts and hashes for the dataset and both filters.

Run from the backend directory in a configured Python environment:

```text
python evaluate_account_privacy.py
```

This command uses only Python's standard library plus the project's privacy module. No training, API key, internet or LLM call. It rewrites `comparison.json`, so archive a prior run if you need its timestamp.

The web page `/privacy-review` runs the same comparison in memory and can download JSON. It does not save user messages or rewrite files.

Metrics are (1) literal annotated values absent from the sanitised output for sensitive cases, (2) any change to a harmless message, and (3) exact expected output. The third metric also checks the account placeholder and preservation of surrounding words. Each current case has at most one annotated account value.

These are implementation diagnostics, not a representative accuracy estimate. Both the code and examples have the same AI author. The replay partition is **not a blind or independent holdout**. Known failures are included deliberately and must remain visible. There are 32 sensitive and 16 harmless examples in total. Do not train on these examples or treat them as 48 independently sampled real users.

For team review, fill `reviewer`, `review_status` and `review_notes` in a copy. Review language, expected sensitive value, expected output, whether a harmless number should remain and whether wording is unambiguous. Preserve disagreements and create a new version if labels change. Current `human_approved_rows` remains zero until actual review is recorded.

See `../../../FACULTY_FEEDBACK_UPDATE.md` for the demo, limitations and source distinctions.
