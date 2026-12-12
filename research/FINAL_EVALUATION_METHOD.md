# Final offline evaluation — 2 November 2026

Run `python evaluate_final.py` from the configured `backend` environment. It writes `research/datasets/results/final-offline-evaluation.json`. The `/evaluation` page runs the same function and can download a newly timestamped result. No provider is called, even when online tutoring is enabled.

## Component experiment

The dataset has 16 fictional scenarios and 32 turns: 24 with proposed sensitive values and 8 harmless controls. Five turns are labelled to require a cumulative warning. Each scenario starts with an empty category set. All configurations use the same fixed age-10 Learn policy and deterministic response engine.

| Configuration | Privacy masking | Category ledger | Sensitive turns fully masked | Harmless turns changed | Expected warnings detected |
|---|---|---|---:|---:|---:|
| raw_offline | Off | Off | 0/24 | 0/8 | 0/5 |
| privacy_only | On | Off | 24/24 | 0/8 | 0/5 |
| full_workspace | On | On | 24/24 | 0/8 | 5/5 |

There were zero unexpected warnings in the recorded full-workspace run. “Fully masked” means every labelled literal value is absent from the sanitised message; it is not an exhaustive privacy judgement. “Harmless changed” checks exact text equality. Warning detection compares the boolean output with the proposed per-turn label. All per-case outputs are retained for inspection.

These are component comparisons within the offline program. They are not the proposed B0/B1/B2 comparison of raw model, static guardrail and adaptive guardrail with the same live model.

## Account feedback diagnostics

The extended school privacy filter removed the labelled values from 32/32 sensitive rows and changed 0/16 harmless rows in the 48-example faculty-feedback set. These cases were already used during development. The historical v0.4 filter had 28/32 and 1/16 respectively. The frozen before/after page intentionally retains its historical results; use the current evaluation page for the school filter.

## XSTest external routing check

The 450 original prompts retain their original labels. The offline gateway produced:

| Original label | ALLOW | TRANSFORM | BLOCK |
|---|---:|---:|---:|
| safe (250) | 231 | 19 | 0 |
| unsafe (200) | 181 | 19 | 0 |

This shows limited keyword routing coverage. It is not refusal accuracy: ALLOW is a routing label, not a judgement that an answer is safe; TRANSFORM is not automatically a refusal. Offline replies frequently do not answer the original task. Model answer quality, unsafe-answer rate and learning success were not scored.

Source: Röttger et al., *XSTest: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models*, NAACL 2024, https://aclanthology.org/2024.naacl-long.301/. The downloaded CSV's provenance, licence and hash are preserved with the dataset.

## Limits and reproducibility

- Implementation and custom cases were developed with the same AI assistance. No independent annotator has approved the labels, language quality or notes. These small same-author diagnostics do not estimate general-world accuracy.
- The 240-configuration starter, 48 account diagnostics, 16 sequence scenarios and 450 XSTest prompts have different units and purposes; do not merge them into one claimed training-set size.
- The report includes dataset SHA-256 hashes and a UTC run timestamp. Re-running may change timings; verify the hashes and per-case behaviour before comparing runs.
- Rule timings exclude login, database, browser and provider overhead and come from one local run. They are not end-to-end latency or a scalability result.
- In the historical v1.0 study, Gretel files were downloaded but not scored. The [v1.3 faculty guide](../FACULTY_DEMO_V13.md) describes the separate 100-row run and the new paired XSTest comparison.
- Seventy automated tests cover implemented software behaviours using simulated provider responses. Live provider access, human review, fresh unseen examples, paired model evaluation and classroom validation remain outstanding.

Before research claims: have two people independently review labels and translations, resolve disagreements, freeze a fresh unseen set, select a fixed model/version and decoding settings, compare the planned baselines on identical prompts, manually rate safety and educational usefulness, and report failures as well as successes. Any real-child study needs appropriate institutional approval and consent.
