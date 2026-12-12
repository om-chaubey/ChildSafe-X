# Regional masking and optional English named-entity recognition

In the school workspace, try the following fictional message in the student privacy preview.

> Mera naam Riya Das hai aur mera school Green Valley hai. Aadhaar 2345 6789 1234, PAN ABCDE1234F, roll no. CSE/23-019.

The preview should show PERSON, SCHOOL, AADHAAR, PAN and ROLL NUMBER. The same masking function processes the student message before an optional model call. Use fictional identifiers in demonstrations.

## Regional rules

The identifier detector looks for contiguous or 4–4–4 Aadhaar-like numbers, PAN-shaped strings (five letters, four digits, one letter), and labelled university roll, enrolment or registration IDs. It also recognizes the unlabelled 13-digit CSE roll shape illustrated in this project's examples. A different university format needs a label or a separate rule. Aadhaar/PAN detection uses shape and context, without an identity lookup or checksum.

Explicit bank/phone labels take priority over a bare 12-digit shape. Bare contiguous numbers starting with 91 retain the existing phone interpretation. Arithmetic cues suppress bare long-number masking. Explicit Aadhaar or roll labels still take effect in maths questions. A shape can match an unrelated identifier or miss an unusual format.

Explicit introductions include English, transliterated Hindi (“mera naam”, “mere school ka naam”) and Devanagari (“मेरा नाम”, “मेरे स्कूल का नाम”). The parser preserves common following clauses such as “hai aur …”. It covers selected first-person forms.

## Optional hybrid mode

By default, regional rules run alone. Set `CHILDSAFE_NER=1` before launching the server, restart it and open a student privacy preview. Enter **I met Riya Mehta in Jaipur.** The hybrid preview should read **I met [PERSON REDACTED] in [LOCATION REDACTED].** Removing the setting and restarting restores the rule-only preview. The recognizer runs locally using the bundled weights and Python's standard library.

The optional recognizer tags capitalized Latin-script person and location names. It uses an averaged perceptron trained with BIO labels, word shapes, neighbouring words and the previous prediction. Explicit rule spans have priority. A missing or unreadable model leaves regional masking active and appears in the mode status.

## Evidence and reproduction

From the backend folder run `python train_school_ner.py`. It regenerates the weights, synthetic evaluation sentences and result counts from seed 119. All examples were constructed for this project. The 593 training sentences use separate templates and people/place lists from the 56 evaluation sentences. The team examined development-set errors while refining the recognizer. These scores describe that small synthetic set.

| Exact typed spans on the 56-sentence set | Count |
| --- | ---: |
| Annotated entities | 72 |
| Correct type and full character range | 54 |
| Missed or incorrectly bounded entities | 18 |
| Extra or incorrectly bounded predictions | 12 |

Precision is 54/66 (81.8%), recall is 54/72 (75.0%), and F1 is 78.3%. A boundary or label error counts as both an extra and a missed entity. Lowercase names, novel phrasing and long multi-word places can be missed. Capitalized subject names can be masked. Use the separately reported Gretel evaluation to discuss performance on public synthetic English documents.

The training script is `backend/train_school_ner.py`, inference is in `backend/app/services/school_ner.py`, and the weights are in `backend/app/services/school_ner_weights.json`. This directory contains the annotated evaluation examples and replayable results.

