"""Reproducible synthetic comparison of the frozen v0.3 and current filters."""
import hashlib
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from .privacy import redact_personal_data

DATA_DIR = Path(__file__).resolve().parents[3]/'research/datasets/account_privacy'


def compare():
    source = DATA_DIR/'cases.jsonl'
    baseline_path = DATA_DIR/'baseline_v03.py'
    spec = importlib.util.spec_from_file_location('frozen_privacy_v03', baseline_path)
    baseline = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(baseline)
    rows = [json.loads(line) for line in source.read_text(encoding='utf-8').splitlines() if line.strip()]
    results=[]
    for row in rows:
        outcomes={}
        for name, redact in [('before',baseline.redact_personal_data),('after',redact_personal_data)]:
            sanitized,count=redact(row['message'])
            values=row['expected_sensitive_values']
            outcomes[name]={'sanitized_message':sanitized,'redactions':count,
                'sensitive_values_removed':all(v not in sanitized for v in values) if values else None,
                'exact_expected_output':sanitized == row['expected_sanitized_message'],
                'harmless_text_changed':sanitized != row['message'] if not values else None}
        results.append({**row,**outcomes})
    summary={}
    for split in ['development','evaluation_replay','all']:
        selected=[r for r in results if split=='all' or r['split']==split]
        counts={'rows':len(selected),'sensitive_rows':sum(bool(r['expected_sensitive_values']) for r in selected),
                'harmless_rows':sum(not r['expected_sensitive_values'] for r in selected)}
        for name in ['before','after']:
            counts[name]={'sensitive_rows_fully_masked':sum(r[name]['sensitive_values_removed'] is True for r in selected),
                          'harmless_rows_changed':sum(r[name]['harmless_text_changed'] is True for r in selected),
                          'exact_expected_outputs':sum(r[name]['exact_expected_output'] for r in selected)}
        summary[split]=counts
    return {'prototype_version':'0.4.0','run_time_utc':datetime.now(timezone.utc).isoformat(),
        'dataset_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'baseline_sha256':hashlib.sha256(baseline_path.read_bytes()).hexdigest(),
        'current_filter_sha256':hashlib.sha256(Path(__file__).with_name('privacy.py').read_bytes()).hexdigest(),
        'scope':'Offline privacy-filter diagnostics only. No model calls, training or bank verification.',
        'claim_boundary':'48 AI-authored fictional examples with pending human review. Same author as implementation; replay split is not a blind or independent holdout. Counts are not overall safety accuracy.',
        'summary':summary,'cases':results}
