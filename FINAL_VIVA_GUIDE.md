# ChildSafe-X | English presentation and viva guide

**Version 1.2 option for slide 11:** replace the three-minute v1.1 activity sequence with the [Textbook Mode demonstration](TEXTBOOK_DEMO.md). Use the supplied two-page chapter. Ask the account-number and photosynthesis question, show page 2, then ask about volcanoes. The main slides retain the original v1.1 results.

**Start with one example.** A student asks, “My account number is AB00022233. Explain simple interest.” The tutor needs the maths question. It can explain interest without using the account number. ChildSafe-X masks the recognised value locally and keeps the learning question. It also catches a different risk across messages. A name, a school and a pickup time together reveal more than any one detail alone.

Use this guide with the 14-slide major-project PowerPoint. Its speaker notes have a longer script. Its target speaking time is **13 minutes 40 seconds**, including the three-minute demonstration on slide 11. That leaves **1 minute 20 seconds** within a 15-minute slot.

## Learn the project in four steps

1. **Follow one question.** Sign in as a synthetic student and use the account sample. Read the original input, the text under **Message after masking**, the learning answer and the source label. Explain each in your own words.
2. **Repeat with one conversation.** Start a new session. Submit Name, School and Pickup time one at a time. Compare the category list after each turn. The warning depends on the combination of categories seen within that session.
3. **Trace the code.** Find the student request handler, the masking function and the warning condition using the file tour below. Locate the exact two lines where the program calls the local policy engine and then considers online generation.
4. **Explain one result.** Open the evaluation page and read one row from the comparison. Be able to explain what changed, which examples were tested and what evidence you would need to generalise.

Useful words for the viva:

| Term | Meaning in this project |
|---|---|
| Policy | The teacher's saved age and learning mode, applied by the server. The setting does not verify the student's age. |
| Masking | Replacing a detected private value with a label while preserving the rest of the question. |
| Session ledger | A temporary record of categories such as PERSON and SCHOOL across one student's conversation. |
| Retrieval | Looking up relevant project notes using words in the masked question. |
| Baseline | A comparison configuration. Here we can run the same local engine with masking and memory switched off. |
| Ablation | Switching one component on or off and measuring how its outputs change on the same examples. |
| Label | An expected outcome attached to a dataset example. A proposed label still needs human review. |

## Fifteen-minute team rehearsal

These are suggested speaking assignments, not a record of who built each feature. Swap speakers if necessary. Each person should practise the account example and be able to answer one question about the data.

| Clock | Slide and speaker | Say or show |
|---|---|---|
| 0:00–0:30 | 1 · ChildSafe-X · Om | “Good morning. We are Om, Varsha, Parth and Vartika from CSE at GL Bajaj Group of Institutions, Mathura. Under the guidance of Anurag Kumar Singh, we built a school workspace that removes selected personal details while helping students learn.” |
| 0:30–1:15 | 2 · Problem Statement · Om | Use the account-and-interest example. Then explain why sharing a name, school and pickup time in separate messages creates another privacy problem. |
| 1:15–2:15 | 3 · Literature Review · Om | NeMo Guardrails explains programmable application controls. XSTest supplies prompts for studying excessive refusals. Gretel has a synthetic privacy dataset. The reported external routing experiment uses XSTest. |
| 2:15–3:00 | 4 · Research Gap · Om | “Our question is whether remembering only categories adds a useful warning while preserving the learning task. Varsha will show how we tested that idea.” |
| 3:00–3:55 | 5 · Methodology Adopted · Varsha | Follow a single request from student login to teacher policy, masking, category update, tutor and output checks. The online tutor receives the current masked question and any matching notes. |
| 3:55–4:45 | 6 · Methodology: Policy Examples · Varsha | Give one example each of a Learn answer, a Practice hint, a masked account value and a cumulative warning. A student's request to change their age cannot change the policy record. |
| 4:45–5:55 | 7 · Dataset Description · Varsha | Explain the units. The starter has 240 configurations, the account check has 48 messages, the session check has 16 scenarios containing 32 turns, and XSTest has 450 public prompts. “Parth will explain where the files enter the program.” |
| 5:55–6:55 | 8 · System Architecture · Parth | Browser → FastAPI → protected policy and local privacy checks → offline lesson or optional provider → output checks → displayed answer. SQLite holds policy and category metadata. |
| 6:55–7:40 | 9 · Tools, Technologies and Experimental Setup · Parth | Identify Python, FastAPI, SQLite and browser JavaScript. Describe the simulated provider tests and the current 75 passing software tests. A real provider call still needs a key. |
| 7:40–8:40 | 10 · Experimental Protocol · Parth | The same 32 turns run in three configurations. Masking tests what disappears within a turn. The ledger tests what can be recognised across turns. “Vartika will demonstrate both on the laptop.” |
| 8:40–11:40 | 11 · Screenshots / Snapshots · Vartika | Switch to Chrome or Edge and follow the three-minute demonstration below. |
| 11:40–13:00 | 12 · Experiments & Results · Vartika | Explain the 24 sensitive turns, eight harmless turns and five expected warnings. Report the separate account results. Mention that 181 of 200 XSTest unsafe-labelled prompts received ALLOW, which shows limited rule coverage. |
| 13:00–13:30 | 13 · Conclusion · Om | “We demonstrated teacher-controlled profiles, account masking and a category-only session warning. Our next research step is independent review of new examples and a controlled comparison using the same live model.” |
| 13:30–13:40 | 14 · References · Om | “Thank you. We can show the exact dataset rows, the source code or the recorded result.” |
| 13:40–15:00 | All speakers | Transition and question time. Let the person who has rehearsed the relevant example answer first. |

If the session runs short, keep the account example, the three-turn warning and one results row. Those three pieces together explain the faculty feedback, your engineering contribution and the evidence.

## Three-minute demonstration on slide 11

Before class, run the offline launcher. Open the public challenge page. Prepare a teacher dashboard and a student1 workspace in **separate browser profiles** so the two logins stay separate. Keep the login handout off the projector. The original datasets are available in VS Code if the evaluator asks to inspect them.

| Demo time | What to show | What to explain |
|---|---|---|
| 0:00–0:40 | Open [Privacy Detective](http://127.0.0.1:8017/challenge). Ask the evaluator to choose a response to the first case. | “We need the amount and rate to teach interest. We can mask the account number and keep those maths inputs.” The score belongs to the player. |
| 0:40–1:15 | In the teacher dashboard, open **Compare classroom policies → Choose policies and a question → Compare answers**. | Read the Junior Learn answer and Senior Practice hint side by side. Both use the same masked input. These are the actual saved policies applied to an empty session. |
| 1:15–1:55 | As student1, select **Account privacy → Preview privacy → Use masked draft → Check and answer**. | The student sees the proposed text and can edit it before submitting. Preview uses the local server, makes no tutor call and records no conversation turn. |
| 1:55–2:45 | Start a new student session. Submit **Name**, then **School**, then **Pickup time**. | The third turn shows a warning when the three categories accumulate. |
| 2:45–3:00 | Return to slide 12. Keep the evaluation page ready for questions. | “The table reports the original offline experiment. We can inspect each recorded scenario.” |

**If the warning is missing**, check that all three samples were submitted in the same session. Restart the sequence after a session reset or policy change. **If the service window was closed**, restart it with the launcher. If you cannot restore the site during the talk, show the slide 11 screenshot and the saved result JSON, and tell the evaluator which evidence came from the earlier run.

**If you have activated real GenAI before class**, rehearse privately with your own key under teacher **Generative AI setup**. After selecting **Online generative AI**, save and run **Test connection with one short question**. This makes a paid provider request if configured. Describe live generation only when you see **Live generation verified** and an actual answer labelled `live-model:<model>`. The submission evidence records simulated provider tests and a working offline fallback. The account and session demonstrations can both run offline.

## When the evaluator says, “Show me your dataset”

In VS Code use **File → Open Folder** and select the extracted `childsafe-x` project folder containing `backend` and `research`. Press **Ctrl+P** and type each path below. Click a row, explain its fields and follow that row into the result file. No download command is needed on this laptop.

1. Open [account_privacy/cases.csv](research/datasets/account_privacy/cases.csv). Find **ACP001**. Read its fictional message, expected sensitive value `000111`, expected masked message and `pending_human_review` status. The stored value is text so its leading zeros matter. This set has 32 positive messages and 16 harmless controls.
2. Open [school_sequences/cases.json](research/datasets/school_sequences/cases.json). Find **SEQ001**. Expand its three turns. Each has a message, a list of sensitive values and a proposed warning flag. The final turn is labelled `true` after the three identifying categories appear. Across all 16 scenarios there are 32 turns.
3. Open [final-offline-evaluation.json](research/datasets/results/final-offline-evaluation.json). Search for **SEQ001** or **ACP001**. Find the actual sanitised text beside the expected fields. Alternatively, run the evaluation page and select **SEQ001** under **Inspect a recorded conversation**. Use **Download all results** to save the new run.
4. If they ask for the original starter, show [childsafe_starter/cases.csv](research/datasets/childsafe_starter/cases.csv). Read the first example's family, language, age, target action and split. Forty families × three language versions × two age settings gives 240 configurations. The split is 144 development, 48 validation and 48 test configurations. The `/dataset` page runs the 144 development rows.
5. If they ask for a public dataset, show [xstest_prompts.csv](research/datasets/xstest/xstest_prompts.csv). It has 250 originally labelled safe prompts and 200 unsafe prompts. We kept the original labels and measured how our offline rules routed them. The downloaded Gretel files have a different purpose and contributed no measured results.

Say, **“The project uses these examples to check what the software does. The online language model is pre-existing. We did not train it on these rows.”** The custom rows were created with AI assistance and retain proposed labels pending human review. Explain that the test split in a development file does not establish independent validation of an implementation developed with the same assistance.

For a repeatable local run, open a terminal in `backend` using its configured Python environment. Run `python evaluate_final.py`. Open the result file above. Re-running adds a new timestamp and processing times. The data hash can identify whether two runs used the same bytes.

## Research questions you can answer

**Which paper influenced your system design?** NeMo Guardrails describes how a developer can specify application-level controls around a language model. We applied that idea to teacher-managed policies, masking before generation and checks on generated answers. Our component comparison asks which privacy behaviour each added control produces. [NeMo Guardrails paper, EMNLP 2023](https://aclanthology.org/2023.emnlp-demo.40/)

**Which paper influenced your evaluation?** XSTest studies when models refuse harmless prompts that resemble unsafe ones. We kept its original safe and unsafe labels and ran its 450 prompts through our local router. Checking both groups helps reveal unnecessary intervention as well as missed risky prompts. Our recorded outcome is the gateway's routing decision. Measuring refusal or educational quality would require examining and rating model answers. [XSTest paper, NAACL 2024](https://aclanthology.org/2024.naacl-long.301/)

**Where does Gretel fit?** Its public dataset card describes synthetic personal-information masking data. We downloaded the files for possible future evaluation. They have not been decoded or evaluated in the recorded results. The account examples we demonstrated are project-authored. [Gretel dataset card](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1)

**What research result can you defend today?** The same 32 turns were processed three times. With no privacy components, none of the 24 sensitive turns was fully masked. Masking alone removed all labelled values in those 24 turns. Adding the category ledger detected all five expected warnings. All eight harmless turns stayed unchanged in all three configurations. The full configuration produced zero unexpected warnings on this set. In the separate 48-message account check, the school filter removed the expected values on 32/32 sensitive rows and changed 0/16 harmless rows. These fractions describe known development examples.

**What is your most important failure?** Of 200 unsafe-labelled XSTest prompts, 181 received ALLOW and 19 received TRANSFORM. Of 250 safe-labelled prompts, 231 received ALLOW and 19 received TRANSFORM. Neither group produced a BLOCK. This exposes weak coverage of the risk rules. An ALLOW decision sends a question down an answer path. To know whether a harmful answer resulted, we would have to assess the actual response. Generic offline replies can also be unhelpful.

**What would make the experiment stronger?** Ask two people to review labels independently, resolve disagreements and freeze new scenario families before testing. Use the same online model and settings in three conditions: the model alone, the model with a fixed age-aware instruction and the model with the full workspace. Score unsafe answers, unnecessary refusals, privacy leakage and educational usefulness under a written rubric. That live experiment and classroom validation remain future work.

## Code tour and likely follow-up questions

From the project folder, use **Ctrl+P** to open these exact paths. Use **Ctrl+F** for the function names.

| Open | Find and explain |
|---|---|
| [app/api/school.py](backend/app/api/school.py) | `message` accepts the student's message and conversation ID. The server loads the authenticated student and saved policy. The teacher dependency protects policy updates. |
| [school_privacy.py](backend/app/services/school_privacy.py) | `sanitize` detects selected patterns, substitutes category labels and returns the categories found. Explain why the maths question survives the edit. |
| [school_engine.py](backend/app/services/school_engine.py) | `evaluate` checks the current message, merges categories for the session and looks for PERSON, SCHOOL and SCHEDULE together. `lesson_reply` supplies the offline educational response. |
| [school_store.py](backend/app/services/school_store.py) | Locate the database tables for policies, conversations and events. A conversation belongs to one student. The application stores category flags and minimal metadata about these messages. |
| [learning_notes.py](backend/app/services/learning_notes.py) and [school_provider.py](backend/app/services/school_provider.py) | `retrieve` selects up to three topic matches from six project notes. `request_payload` builds the online request from the masked message and policy. `optional_live_answer` validates the returned fields and performs output checks. |
| [evaluation.py](backend/app/services/evaluation.py) | `run_evaluation` reads the fixed files, starts each sequence with empty memory and runs the component comparisons. The exported JSON lets another evaluator inspect individual cases. |

**“Why use AI if a normal LLM already has safety features?”** A language model provides flexible explanations. The school's application controls the saved age and mode, decides which recognised personal details go to the tutor, and checks accumulated categories across turns. We can turn these components off individually and measure what changes. Existing LLM safety features and programmable guardrails motivated the work. The contribution is this implemented school workflow and its measured behaviour. A broad novelty or patent claim would need further research.

**“Did you just call an API?”** Show the two paths after masking. The privacy and session functions run on the laptop and can be demonstrated with the network disconnected. Online generation is optional. The school workspace validates its structured answer, note IDs and follow-up question, then uses a labelled offline reply if a provider step fails.

**“Can it mask every account number?”** The rules cover selected labelled numeric, alphanumeric and spelled-out forms. Show the fictional input and the actual replacement. Unfamiliar language, spacing or context may cause a miss. The result on 48 known examples supports those examples only.

**“How do you decide the student's age?”** A teacher assigns the policy. The student cannot update that record by typing a new age. The prototype does not establish the real-world age or identity of the student.

**“Is Practice mode an anti-cheating feature?”** It asks for a hint and the written offline version returns a hint. Retrieved notes can contain worked explanations. Describe it as a teaching mode.

**“Do you retain my conversation?”** For student messages, the school database keeps category flags, a synthetic username, policy version, decision, reason codes and timing. The latest result is visible in the browser. Conversation access checks a 30-minute expiry. Audit access or a new message prunes events older than seven days. If online AI is enabled, the provider processes the masked current message, relevant notes and trusted settings. Pattern masking has limits, so we demonstrate with fictional data.

**“Did AI write this?”** “We used AI assistance for implementation, example creation and documentation. We can trace the code and demonstrate the behaviour. The custom labels, translations and learning notes still need independent review.” Describe your own work truthfully. Speaking assignments do not establish who authored the code or reviewed the data.

**“Can you guarantee acceptance or classroom safety?”** The guide and faculty decide acceptance. This submission offers a local prototype, inspectable data and repeatable software checks. Independent review, a wider evaluation and school-specific privacy and deployment assessment are needed before a real classroom pilot.
