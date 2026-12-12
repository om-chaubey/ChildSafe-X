# Fictional session-privacy development scenarios

`cases.json` contains 16 scenarios with 32 turns (24 sensitive, 8 harmless). Five turns have a proposed cumulative-warning label. Messages use fictional values and selected English, Hindi or Hinglish patterns. Every scenario has `review_status: pending_human_review`.

The cases were AI-authored while the rules were developed. They are a development set, not independent test data, training data or real child conversations. The expected labels are hypotheses requiring team review.

Fields: `case_id`, `language`, `source`, `review_status`, and `turns`. Each turn contains the message, exact fictional values expected to be removed, and a boolean expected combination warning. The evaluator resets memory between scenarios and preserves category flags between turns within one scenario.

Run the current comparison from `backend` with `python evaluate_final.py`, or use `/evaluation`. Do not silently edit this frozen dataset; version changes and retain the earlier hash/results. See `research/FINAL_EVALUATION_METHOD.md` for exact metric definitions and limits.
