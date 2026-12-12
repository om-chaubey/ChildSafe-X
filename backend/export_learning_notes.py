"""Export the actual project retrieval corpus for an evaluator to inspect."""
import json
from pathlib import Path
from app.services.learning_notes import all_notes

if __name__ == '__main__':
    destination = Path(__file__).resolve().parents[1] / 'research/datasets/learning_notes/notes.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps({'purpose': 'Project learning-note corpus, not model training data',
        'review_status': 'pending_human_review', 'notes': all_notes()}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Exported {len(all_notes())} project learning notes.')
