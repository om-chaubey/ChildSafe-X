# ChildSafe-X: faculty feedback and account-number improvement

Prepared on 1 November 2026. Prototype v0.4.0.

## What was changed

Faculty reported that account-number masking was incomplete. The old filter recognised emails and broadly treated long numeric strings as phone numbers. That could remove some accounts by accident, miss shorter ones and hide useful educational numbers.

The updated filter recognises nearby account labels in English, Hindi and Hinglish. It replaces supported numeric account values with `[ACCOUNT NUMBER REDACTED]`, then passes the sanitised message into the existing policy and response pipeline. The output audit uses the same detector and replaces replies containing detected identifiers. Selected English requests for account numbers are also caught by the output audit.

Supported examples include “bank account number”, “account no.”, “a/c”, “खाता नंबर”, “खाता संख्या” and “khata number”. The prototype accepts 6–18 decimal digits, including spaces and hyphens. This is a chosen implementation range, not a universal banking standard. It does not validate an account against a bank.

## Evidence you can show

| Diagnostic on 48 fictional examples | Previous filter | Updated filter |
|---|---:|---:|
| Account values removed, out of 32 sensitive messages | 19 | 28 |
| Harmless messages changed, out of 16 (lower is better) | 8 | 1 |
| Exact match to the proposed sanitised message, out of 48 | 8 | 43 |

The exact-match measure also requires the correct account placeholder and preservation of surrounding text. Removing a value as a PHONE counted as removal in the first measure, but not as an exact account-labelled answer. We do not conceal the old filter's partial success.

The 32 development examples contain 20 sensitive and 12 harmless messages. The 16 evaluation-replay examples contain 12 sensitive and 4 harmless messages. These are two reporting partitions, **not a blind independent holdout**: the same AI assistant authored the data and implementation and has seen all 48 cases. All labels and translations remain pending human review. There are no real banking records. These numbers are not overall AI safety accuracy or a population estimate.

All **41 automated software tests passed**. Tests cover selected input masking, preserving educational text, multiple identifiers, sending only masked values to a test generator, replacing leaking replies, and the existing project checks. One existing dependency deprecation warning remains. Test generators are simulated; this does not establish behaviour of a live LLM.

## Three-minute demonstration

1. Start `OPEN_DEMO.cmd` from the project folder, if the server is not already running. Keep its window open. Use Chrome or Edge and open http://127.0.0.1:8017/ — the application runs locally and can be shown outside this chat.
2. Click **Account number**, then **Check & respond**. Show the message after masking. `000111` should become `[ACCOUNT NUMBER REDACTED]`. The reply is labelled as a local scripted response.
3. Open http://127.0.0.1:8017/privacy-review and click **Run before-and-after comparison**. Explain the denominators: 32 sensitive examples and 16 harmless examples.
4. Inspect **ACP001**: the old filter leaves a six-digit account value; the updated filter masks it.
5. Inspect **ACP023**: the speed-of-light number is preserved by the updated filter.
6. Inspect **ACP041**: a spelled-out account remains unmasked. Show **ACP045** too: a ten-digit maths number is incorrectly masked as a phone.
7. Click **Download 48 examples (CSV)** if the evaluator asks for the dataset. Show the message, expected output, source and review-status columns. Click **Download results (JSON)** for the run record.

Use only made-up details. Do not enter anyone's actual account number during the demonstration.

## What to say

“You pointed out an account-number masking gap. I used that feedback to add context-aware rules for labelled numeric account values. I compared the old and updated filters on 48 fictional examples. The updated filter removed account values in 28 of 32 sensitive examples, compared with 19 previously, while changing fewer harmless examples. Four account examples still fail, and one harmless ten-digit maths number is mistaken for a phone. The examples and labels were prepared with AI assistance and still need our team's review. I am showing a tested prototype improvement, not claiming universal protection.”

## If they ask where the data came from

Keep these sources separate:

| Source | Purpose and current status |
|---|---|
| New account-privacy dataset, 48 examples | AI-authored fictional diagnostics for this improvement; connected and executed; human review pending. Not from a research paper. |
| Existing ChildSafe starter, 240 configurations | 40 scenario families × 3 languages × 2 age settings; AI-authored; 144 development rows connected to the original dataset page. This is a separate dataset, unchanged by this update. |
| XSTest, 450 prompts | Public external dataset downloaded for future refusal evaluation. It was not used to produce the account-masking counts. |
| Gretel PII masking dataset | Public synthetic English privacy data downloaded for future evaluation. Parquet files have not been decoded locally; no results from it are claimed here. |

## Research papers and how they relate

1. **Röttger et al., XSTest: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models, NAACL 2024.** It provides 250 safe prompts and 200 unsafe contrasts for studying inappropriate refusals. It motivates checking that safety mechanisms preserve legitimate uses. Our harmless-number checks measure unwanted masking, a different task; they are not XSTest results. [Paper and publication record](https://aclanthology.org/2024.naacl-long.301/) · [PDF](https://aclanthology.org/2024.naacl-long.301.pdf).
2. **Rebedea et al., NeMo Guardrails: A Toolkit for Controllable and Safe LLM Applications with Programmable Rails, EMNLP 2023 System Demonstrations.** It is related work on programmable controls around LLM applications. It shows that the general gateway idea already exists. ChildSafe-X does not integrate this toolkit and does not claim to invent guardrails. [Paper and publication record](https://aclanthology.org/2023.emnlp-demo.40/) · [PDF](https://aclanthology.org/2023.emnlp-demo.40.pdf).
3. **Gretel PII masking dataset card.** This documents a synthetic English dataset, including privacy-entity annotations. It is a dataset source, not a separately verified peer-reviewed paper. [Official dataset card](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1).

The sources above were checked on 1 November 2026. None validates this prototype's account detector. A suitable question for the next experiment is: “Does adding context-aware privacy detection reduce sensitive-data exposure while retaining useful educational text?” Novelty and superiority have not been established.

## Remaining limitations

- Spelled-out numbers, alphanumeric accounts, unsupported labels and values outside the length range may remain visible. The filter does not support every bank or all language forms.
- Bare ten-digit values are conservatively treated as phones and can hide maths examples. Narrowing the old broad phone pattern also means some unlabelled nonstandard phone formats may no longer be detected.
- Several numeric values separated only by spaces may be interpreted as one candidate. Adjacent account lists, obfuscation and multi-turn disclosures need more work.
- Names, school names, addresses, protected age profiles and broad multilingual safety are not solved by this change.
- Offline scripted replies do not establish answer quality or learning improvement.

## What the team should do next

1. Have two team members independently check the 48 messages, expected outputs and English/Hindi/Hinglish wording. Record reviewer names and disagreements. A proposed division: Om and Varsha review labels; Parth and Vartika independently check translations and harmless examples. This is a suggestion, not a completed review.
2. Work on a copy of `research/datasets/account_privacy/cases.csv`. The live app reads `cases.jsonl`; editing the CSV does not automatically update it. Keep the original report and version any corrected dataset before rerunning.
3. Ask someone who has not seen the detector to write 20 new fictional cases: 10 sensitive and 10 harmless, with varied wording. Freeze that file before looking at results. Never move a failed case into development and continue calling it unseen; use a new test set after tuning.
4. Repeat the comparison and report errors by language and format. Preserve actual failures. Later, evaluate on a suitable subset of a public privacy dataset with its original provenance and a documented labelling procedure.

The earlier presentation and beginner guides describe previous versions. Use the accompanying one-slide feedback update for this milestone; do not replace their historical counts without explaining the date and version.
