"""Run from backend: python evaluate_account_privacy.py"""
import json
from app.services.privacy_review import DATA_DIR, compare

if __name__ == '__main__':
    report=compare()
    target=DATA_DIR/'comparison.json'
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report['summary'],indent=2))
    print('Saved comparison.json. Synthetic diagnostic only; human review pending.')
