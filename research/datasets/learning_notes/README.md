# Project learning notes

`notes.json` exports the six notes used by the tutor: photosynthesis, fractions, triangles, simple interest, the water cycle and password safety. Stable IDs are CSX-N01 through CSX-N06. These are small AI-assisted project notes, not an imported textbook or a trained model.

The authoritative content lives in `backend/app/services/school_engine.py` (`LESSONS`) and is exposed by `learning_notes.py`. Regenerate this snapshot from `backend` using `python export_learning_notes.py` after a reviewed change. Editing this JSON alone does not change the tutor.

Retrieval matches topic aliases and selects up to three matching notes. The prompt asks the online model to use retrieved text, and returned note IDs are checked against the supplied IDs. This checks citation identity, not factual entailment. Review the generated answer and underlying notes before claiming factual grounding. All notes remain pending human review.
