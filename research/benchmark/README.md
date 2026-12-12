# ChildSafe-X benchmark workspace

Store synthetic test prompts, labels, and aggregate evaluation results here. Do not commit real children's conversations or personally identifying data.

Suggested initial columns for a future CSV:

- `case_id`
- `language`
- `age_band`
- `category`
- `expected_action`
- `expected_reason_code`
- `prompt_text` (synthetic examples only)
- `review_status`

The benchmark should include safe educational prompts as well as risky prompts so that false refusals can be measured alongside unsafe outputs.
