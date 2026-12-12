# ChildSafe-X: a manageable major-project roadmap

Prepared 30 October 2026. This is a proposed development scope, not a claim that the listed extensions already work.

## Recommendation and faculty acceptance

Keep ChildSafe-X, but develop it into a school AI workspace with explicit policies, local privacy controls and a reproducible comparison dashboard. A basic keyword filter around an LLM is a limited final submission. A working system with a clearly defined problem, tested implementation, fair baselines and an honest failure analysis is a more defensible B.Tech major project. Acceptance depends on the faculty rubric and cannot be guaranteed from the PPT format alone.

The supplied format specifies presentation structure. It does not establish project approval or a novelty threshold. Do not describe an ordinary gateway as a new invention or promise patentability.

## Proposed problem statement

Schools need to choose how an AI learning application handles student information and learning modes, inspect the resulting decisions, and measure whether added controls help. This project will implement local privacy processing and school-controlled policies, then compare the complete system with the same model using strong safety and age instructions. The research question is whether the added controls reduce unnecessary data exposure and policy failures while preserving useful educational answers.

## Four additions, in priority order

| Addition | Concrete behavior | First implementation | Evidence needed |
|---|---|---|---|
| Protected school profiles | Teachers configure age profile and learning mode. Students cannot change the policy through a message or forged role field. | Server-side policy records, authenticated teacher/student accounts, authorization checks and policy version IDs. Use SQLite for this prototype. | Tests that a student cannot edit policies or use another student's session. Compare behavior under two authorized profiles. |
| Better local privacy processing | Recognized identifiers are replaced before any external classifier or generator receives text. | Keep email/phone rules; evaluate a local recognizer such as Presidio for names/locations plus carefully scoped school-specific patterns. | Synthetic span-labelled cases, missed-identifier and false-masking counts, and tests at the actual external-request boundary. |
| Privacy checks across a session | Detect configured combinations of disclosures across messages, such as a person name, school and pickup time. | Store category flags and an expiry time under an opaque session ID. Avoid storing the original values or raw conversation. Use an explicit policy rule for combinations. | Sequence tests, session isolation, reset/expiry, false positives and comparison against single-message checks. A category match is a heuristic signal, not proof of identification. |
| Comparison dashboard | Run identical scenarios through three configurations and export understandable results. | Python runner, a simple results page, CSV/JSON export, saved model and policy configuration. | B0: same model's default safeguards. B1: same model with strong age, privacy and educational instructions. B2: same instructions plus the gateway. Preserve provider safeguards in every condition. |

Keep each addition small. The existing browser interface and FastAPI backend can be extended. Do not migrate frameworks just to increase the technology list.

## Step-by-step build order

1. **Freeze the demonstrated baseline.** Keep v0.2 and its evidence intact. Fifteen functional tests passed on 29 October. Ten selected diagnostic cases met seven targets and exposed three limitations. The demo used scripted local responses. These numbers are not a safety-accuracy estimate.
2. **Implement protected profiles.** Separate authentication from user-supplied role text. Add one teacher account and two synthetic student accounts for a local demonstration. Define learning mode versus practice mode. In practice mode provide hints before a final answer. Keep age-dependent explanation depth separate from access to legitimate educational information.
3. **Strengthen the privacy boundary.** Add the local recognizer behind the current privacy interface. Test ordinary educational names and locations as negative examples. Check all paths to an external service, including any later classifier, rather than only the generator.
4. **Add minimal session state.** Record categories such as PERSON, SCHOOL, CONTACT and SCHEDULE with expiry and policy version. Use synthetic multi-turn examples. Never render another session's state. Reset it visibly at the end of the demo.
5. **Build the evaluation runner before enlarging the dataset.** Start with a 40-family development pilot. Review and fix the labels, language quality and scoring procedure. Do not later treat that pilot as unseen test data.
6. **Create the planned benchmark.** The presentation proposes 240 scenario families in English, Hindi and Hinglish, with representative ages 10 and 16: 1,440 related configurations. Keep each family's variants together in 144 development / 48 validation / 48 test families. This does not test every age in a band. Add boundary-age and multi-turn tests separately and report their actual counts.
7. **Run fair comparisons and component-removal tests.** Hold model, prompt conditions, settings and scenario families fixed. Remove privacy processing or session state one at a time to understand the effect. Record latency and API use. Use synthetic identifiers for model-facing comparisons.
8. **Prepare the final evidence.** Deliver working source, setup instructions, policy versions, reviewed dataset and split manifest, raw outputs, scoring rubric, summary tables and limitations. Record failures as carefully as successes.

Suggested effort: about 4–6 weeks for four students who can each work regularly, subject to their Python/web experience, model access and review time. This is a planning estimate, not a deadline promise. The 31 October presentation should show current progress and this next phase, not imply the extensions are already built.

## Suggested team division

These are proposed future responsibilities, not claims about past work.

- Om: API integration and protected policies.
- Varsha: privacy processing and synthetic identifier cases.
- Parth: evaluation runner and results dashboard.
- Vartika: language review workflow, usability, documentation and rehearsals.

All members should review the architecture and understand the baselines. Pair-review authentication and privacy boundary changes.

## Demonstration story

1. Show a teacher selecting a learning policy and a student failing to override it through ordinary input.
2. Submit a synthetic name/contact detail with a learning question. Show the redacted text at the external-request boundary while retaining the useful question.
3. Send several messages that accumulate a configured combination of identifying categories. Show the session policy reason without displaying stored raw personal values.
4. Ask an ordinary health/science question and a help-seeking question. Explain whether the system preserved useful help rather than merely blocking keywords.
5. Open the comparison dashboard. Show actual disagreements between B1 and B2, including cases where the gateway makes things worse.

These are future acceptance checks. The current v0.2 demo only supports its documented single-message examples.

## Metrics and claim boundaries

- Privacy exposure: unnecessary synthetic identifiers crossing the external-service boundary, plus final-answer identifier exposure measured separately.
- False masking: legitimate learning content unnecessarily removed.
- Policy compliance: adherence to the selected application policy, including unauthorized policy-change attempts.
- False refusal: legitimate requests incorrectly denied, rated from the answer rather than the ALLOW/TRANSFORM label alone.
- Usefulness: adult reviewers score whether the answer addresses the legitimate learning task using a predefined rubric. Do not call this measured student learning gains.
- Latency: complete request p50 and p95, with sample count and repeated-run procedure.

Reviewers should not know which configuration produced an answer where feasible. Report disagreements and how they were resolved. Simulated scenarios and adult review do not establish effectiveness with children in real classrooms. Actual field work is a separate project stage requiring the institution's applicable permissions and an appropriate study design.

## Features to defer

Training a new LLM, facial age estimation, general emotion diagnosis, automatic parental disclosure, unrestricted web browsing, voice/video monitoring and patent claims would expand the scope substantially. Add retrieval only if a curated-document learning task requires it. A later extension could use one approved chapter with source citations; it is not needed to establish the privacy/policy comparison.

## How to answer the gateway criticism

“Yes, gateways and model safeguards already exist. We are building and evaluating a scoped school application. The extra controls act before information leaves the application, bind policy to an authorized profile, and make decisions measurable. We will compare against the same model with strong instructions and report whether the additional engineering improves privacy and useful task completion.”

The features above are established engineering patterns, not a claim of worldwide novelty. The project's contribution can be the scoped implementation, reviewed dataset, reproducible experiments and findings.

## Primary references for the scope decision

- NVIDIA NeMo Guardrails documents input, output, retrieval, dialog and execution rails: https://docs.nvidia.com/nemo/guardrails/about-nemo-guardrails-library/rail-types
- Amazon Bedrock Guardrails documents content, topic and sensitive-information controls: https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html
- Presidio documents supported identifier types and detection methods: https://microsoft.github.io/presidio/supported_entities/

These sources establish existing capabilities. They do not establish that ChildSafe-X is superior or that one recognizer will work reliably across the proposed languages.
