# ChildSafe-X v1.2 | Textbook Mode

**Two-minute faculty demonstration.** Prepare the [school workspace](http://127.0.0.1:8017/) in two separate browser profiles. Sign in as `teacher` in one and `student1` in the other. Use the offline launcher for this demonstration. Keep login details off the projector.

| Time | Action and speaking cue |
|---|---|
| 0:00–0:30 | **Choose the reading.** In the teacher dashboard, open **Textbook Mode → Manage textbook**. Choose [Plants_and_Light.pdf](examples/Plants_and_Light.pdf), enter **Plants and light** as the chapter title, then click **Upload chapter**. Say, “The teacher chooses the source our students can consult.” |
| 0:30–1:05 | **Ask a question.** In the student workspace, open **Textbook Mode → Ask the textbook**. If it was already open, click **Refresh chapter**. Enter **My account number is AB00022233. How do plants make food?** and click **Ask chapter**. Open **Question after privacy checks** and point to the mask and the preserved science question. |
| 1:05–1:35 | **Verify the answer.** The offline Learn answer quotes the passage about photosynthesis. Click **Open PDF · page 2** beside that passage. Read the matching line on the page, “Green plants make food through photosynthesis.” Say, “You can check the answer against the teacher's original chapter.” |
| 1:35–2:00 | **Try a question outside the chapter.** Return to the student workspace and ask **How do volcanoes erupt?** Point out that the app reports it could not find an answer in this chapter. |

### If faculty ask about the implementation

- **Where does the answer come from?** Offline, the app matches words from the masked question against page-numbered passages. Learn mode shows a passage. Practice mode asks the student to use the page as a hint. An enabled OpenAI model can explain selected passages; accepted explanations carry a live source label. Live verification requires your own key.
- **Does switching modes erase the privacy history?** A chapter question is a turn in the same learning session. The name, school and pickup-time category combination can still trigger the session warning. The logged turn uses category metadata.
- **What are the limits?** One selectable-text PDF is active at a time, up to 5 MiB and 80 pages. Replacing it invalidates earlier page links. Students can read the whole original PDF, so the teacher should choose classroom-shareable material. Word matching can miss paraphrases. A citation lets the reader check whether a passage supports the explanation.
- **What was tested?** The v1.2 project suite passed **90 software tests**. These cover implementation behaviour, including upload, retrieval, privacy sessions and simulated provider responses. Classroom learning outcomes and live model answer quality still need study.
