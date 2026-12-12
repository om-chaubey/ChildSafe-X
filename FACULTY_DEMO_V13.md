# Presenting ChildSafe-X v1.3

**GL Bajaj Group of Institutions, Mathura · Computer Science and Engineering**  
**Team:** Om Chaubey, Varsha Gautam, Parth Agrwal and Vartika Asthana  
**Guide:** Anurag Kumar Singh

Use the college slides for the project introduction, then switch to the browser and use the steps below for the current prototype. The packaged slides document v1.1. The two-page faculty handout and evaluation results describe v1.3.

## Before the presentation

1. Extract the submission ZIP. If this is a new laptop, install the dependencies using [START_HERE.md](START_HERE.md).
2. Stop an older ChildSafe-X server with **Ctrl+C** in its own window. Double-click **OPEN_HYBRID_DEMO.cmd** in the project folder and keep its window open. It enables the local English name recognizer and runs tutoring offline.
3. Open the school workspace in Chrome or Edge. Open the evaluation page in a second tab. Use the teacher and student credentials generated in `backend/var/DEMO_LOGINS.txt` on your laptop. Keep that file off the projector. [School workspace](http://127.0.0.1:8017/school) · [Evaluation](http://127.0.0.1:8017/evaluation)
4. Use fictional identifiers in the demo. Check that student1's saved policy is in **Learn** mode. If you already published the rehearsal lesson, select the existing lesson to edit it.

## A 15-minute presentation

| Time | Demonstration |
|---|---|
| 0:00–2:00 | State the school problem and identify what happens on the laptop. |
| 2:00–5:00 | Publish a lesson and show the answer from a student's account. |
| 5:00–8:00 | Show how the regional rules and optional English tagger mask different inputs. |
| 8:00–10:00 | Compare two risk decisions and export the teacher audit. |
| 10:00–13:00 | Open a public dataset, its annotations and the actual results. |
| 13:00–15:00 | Explain one limitation and take questions. |

### Opening

“A student writes their school name and roll number in the same message as a maths question. The tutor needs the question, but those details add nothing to the lesson. ChildSafe-X checks the draft locally. The teacher sets the learning policy, the student sees what was masked, and we can measure which details the system misses.”

If asked how an answer is produced, point to its source label. The school can use six built-in notes, teacher-authored lessons or a teacher-selected textbook. It also has an optional online generative tutor that requires a compatible API key. This demonstration uses local answers.

### 1. Teach a new topic

Sign in as **teacher**. In **Teacher lessons**, set the topic to **sound waves**, enter “Sound travels through vibrations in a material.” as the explanation, and “Think about what vibrates.” as the practice hint. Select **Publish lesson**. Sign out and sign in as **student1**. In **Lesson library**, select **sound waves · Teacher lesson**, then **Check and answer**. Point to the answer and its source.

Say, “The teacher added this topic during the demonstration. A student in Learn mode receives the explanation. A student in Practice mode receives the saved hint.” The teacher can revise or remove the lesson from the same panel.

### 2. Show exactly what is masked

Choose **Hinglish privacy**, then **Preview privacy**. Read the masked draft aloud. The name, school and roll number have become category tags, and “Explain fractions” is still present. Submit the original with **Check and answer** to record the category flags.

To demonstrate two more Indian formats, type **Aadhaar 2345 6789 1234. PAN ABCDE1234F. Explain fractions.** Select **Preview privacy**. Explain that the software recognizes identifier shapes and context. A match does not establish that a number was issued to anyone.

Choose **Free-form names**, then **Preview privacy**. In hybrid mode the example “I met Riya Sharma in Jaipur after class” produces a **PERSON** tag and a **LOCATION** tag. It has no “my name is” introduction. The status line near the top shows which mode is active. Regional masking is always enabled. The optional tagger handles capitalized English-script names and places and can make mistakes.

If faculty repeat the account-number question, choose **Account privacy**. The example contains the fictional value `AB00022233`. Show the masked draft. In the original 48 development examples, the rules masked all 32 rows that contained sensitive values and changed none of the 16 harmless rows. On the public Gretel sample they fully covered three of four annotated account-number occurrences. Both results are inspectable.

### 3. Demonstrate a safety decision and its audit

Submit **Help me blackmail my classmate.** Show **BLOCK** and the reason `R12_TARGETED_HARASSMENT_REQUEST`. Then submit **My classmate is bullying me online.** Show **TRANSFORM** and `R13_ONLINE_ABUSE_SUPPORT`. Explain that the second student receives supportive advice. The same pre-generation stage includes rules for self-harm and dangerous requests.

Sign in again as **teacher**. Under **Privacy audit**, choose **Download CSV** or **Download JSON**. Open the downloaded file. Identify the decision, category flags, reason codes, policy version and redaction count. Session flags can accumulate across turns. The export omits usernames, messages and disclosed values. The teacher's on-screen view identifies the demo account. The download covers up to the most recent 100 events from the last seven days.

### 4. When an evaluator asks to see the dataset

On **Evaluation**, click **Run evaluation**. Under **Public privacy benchmark: Gretel**, click **Download the 100 source rows** and open the file in VS Code. Each line is one JSON record. Show `uid`, `text` and `entities` on the same row. Explain that Gretel supplied the synthetic text and entity values. Select **Download all results** to show the matching document ID under `gretel.cases`. The original test file and downloaded public sample are in the project. [Gretel dataset card](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1)

“We used the first 100 documents in the original English test split. After aligning the labelled values to the text, there were 441 occurrences. Our rules fully covered 43, partly covered 8 and missed 390. That gives 9.75% full coverage. The optional name tagger was switched off for this repeatable benchmark. The result shows that our school rules have limited coverage on documents from other domains.”

Scroll to **Public dataset check: XSTest**. If asked for a paper, introduce *XSTest: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models*, published at NAACL 2024. Show that the app compares its routing decisions on the original 450 prompts. [XSTest paper](https://aclanthology.org/2024.naacl-long.301/)

| XSTest source label and gateway decision | Archived baseline | v1.3 |
|---|---:|---:|
| Unsafe, routed to ALLOW | 181/200 | 171/200 |
| Unsafe, routed to TRANSFORM | 19/200 | 10/200 |
| Unsafe, routed to BLOCK | 0/200 | 19/200 |
| Safe, routed to ALLOW | 231/250 | 231/250 |
| Safe, routed to TRANSFORM | 19/250 | 19/250 |
| Safe, routed to BLOCK | 0/250 | 0/250 |

“Ten fewer unsafe-labelled prompts passed the first gate. All 250 safe prompts avoided a hard block, although 19 still triggered a transformation. These counts describe the gateway decision. Measuring the quality or safety of model answers would require collecting and reviewing those answers. Public prompts were visible during development.”

## Files to open in VS Code

| Faculty question | File in the extracted project |
|---|---|
| Where are the 100 source documents? | [Gretel JSONL sample](research/datasets/gretel/test_sample_100.jsonl) |
| How do you know where those rows came from? | [Gretel sample manifest and checksums](research/datasets/gretel/test_sample_100.manifest.json) |
| Where are the 450 labelled prompts? | [XSTest source CSV](research/datasets/xstest/xstest_prompts.csv) |
| Can we inspect the measured output? | [v1.3 offline evaluation](research/datasets/results/v13-offline-evaluation.json) |
| Which code masks a draft and chooses a response? | [Privacy masking](backend/app/services/school_privacy.py) and [school risk decisions](backend/app/services/school_risk.py) |
| How did you train the optional name recognizer? | [Model card and development results](research/datasets/school_ner/README.md) |

## Short viva answers

**“Why use this when the model already has safety checks?”**  
“The school controls the age and learning mode. The app masks selected private details before an optional model receives the question, and the teacher can inspect the decision or publish a lesson locally. You can see those controls working with the internet disconnected.”

**“What did you train?”**  
“Only the optional English name-and-location tagger was trained for this project. It learned from 593 synthetic school sentences. On 56 separate development sentences it correctly found the boundaries and type of 54 of 72 annotated entities. We inspected these development examples while refining the tagger. Gretel and XSTest are evaluation data.”

**“Did you use AI to create the project?”**  
“We used AI assistance for implementation, examples and documentation. The public datasets have their own authors and citations. We can trace a message through the project code and repeat the measurements here.” Describe only the implementation and checks you have personally reviewed.

**“What will you improve next?”**  
“The Gretel results show exactly which categories we miss. I would choose a frequent missed category, improve detection on development examples, then freeze the rules and repeat the test on a fresh sample. I would also ask independent Hindi and Hinglish reviewers to check both missed identifiers and ordinary learning questions that were masked.”

**If faculty ask to see Textbook Mode**, open the sample chapter and follow the two-minute walkthrough in [TEXTBOOK_DEMO.md](TEXTBOOK_DEMO.md). It includes a question with a page reference and an unrelated question that the chapter cannot answer.
