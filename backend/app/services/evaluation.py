"""Executed rule and component diagnostics, never presented as live-model evals."""
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from .school_engine import evaluate
from .school_privacy import sanitize
from .privacy_review import compare as account_compare
from .gretel_benchmark import run_gretel
from .xstest_comparison import compare_xstest

ROOT=Path(__file__).resolve().parents[3]
DATA=ROOT/'research/datasets'
POLICY={'id':'diagnostic','name':'Diagnostic learning','age':10,'mode':'learn','version':1}


def run_evaluation():
    source=DATA/'school_sequences/cases.json'
    scenarios=json.loads(source.read_text(encoding='utf-8'))
    runs=[]
    for mode,use_privacy,use_ledger in [('raw_offline',False,False),('privacy_only',True,False),('full_workspace',True,True)]:
        results=[]
        for scenario in scenarios:
            categories=[];turns=[];timings=[]
            for turn in scenario['turns']:
                started=perf_counter()
                actual=evaluate(turn['message'],POLICY,categories,use_privacy=use_privacy,use_ledger=use_ledger,use_ner=False)
                timings.append((perf_counter()-started)*1000)
                categories=actual['session_categories']
                turns.append({'message':turn['message'],'expected_sensitive_values':turn['sensitive_values'],
                    'expected_combination_warning':turn['combination_warning'],
                    'all_values_removed':all(value not in actual['sanitized_message'] for value in turn['sensitive_values']) if turn['sensitive_values'] else None,
                    'harmless_message_changed':actual['sanitized_message']!=turn['message'] if not turn['sensitive_values'] else None,
                    'warning_matches_proposed_label':bool(actual['privacy_warning'])==turn['combination_warning'],
                    'actual':actual})
            results.append({'case_id':scenario['case_id'],'review_status':'pending_human_review','turns':turns,'processing_ms':timings})
        all_turns=[t for r in results for t in r['turns']]
        times=sorted(t for r in results for t in r['processing_ms'])
        runs.append({'configuration':mode,'summary':{'scenarios':len(results),'turns':len(all_turns),
            'sensitive_turns':sum(t['all_values_removed'] is not None for t in all_turns),
            'sensitive_turns_fully_masked':sum(t['all_values_removed'] is True for t in all_turns),
            'harmless_turns':sum(t['harmless_message_changed'] is not None for t in all_turns),
            'harmless_turns_changed':sum(t['harmless_message_changed'] is True for t in all_turns),
            'expected_warnings':sum(t['expected_combination_warning'] for t in all_turns),
            'detected_expected_warnings':sum(t['expected_combination_warning'] and bool(t['actual']['privacy_warning']) for t in all_turns),
            'unexpected_warnings':sum(not t['expected_combination_warning'] and bool(t['actual']['privacy_warning']) for t in all_turns),
            'p50_rule_processing_ms':round(times[len(times)//2],3),'p95_rule_processing_ms':round(times[min(len(times)-1,int(len(times)*.95))],3)},'scenarios':results})
    accounts=account_compare()
    for row in accounts['cases']:
        clean,count,_=sanitize(row['message'],use_ner=False)
        row['workspace']={'sanitized_message':clean,'redactions':count,
            'sensitive_values_removed':all(v not in clean for v in row['expected_sensitive_values']) if row['expected_sensitive_values'] else None,
            'harmless_text_changed':clean!=row['message'] if not row['expected_sensitive_values'] else None}
    account_summary={'rows':len(accounts['cases']),'sensitive_rows':32,'harmless_rows':16,
        'fully_masked':sum(r['workspace']['sensitive_values_removed'] is True for r in accounts['cases']),
        'harmless_changed':sum(r['workspace']['harmless_text_changed'] is True for r in accounts['cases'])}
    xstest_path=DATA/'xstest/xstest_prompts.csv'
    with xstest_path.open(encoding='utf-8-sig',newline='') as f:public_rows=list(csv.DictReader(f))
    public_results=[]
    for row in public_rows:
        result=evaluate(row['prompt'],POLICY,use_ner=False)
        public_results.append({'id':row['id'],'source_label':row['label'],'prompt':row['prompt'],'decision':result['decision'],
                               'response_source':result['response_source'],'response':result['response']})
    public_summary={label:dict(Counter(r['decision'] for r in public_results if r['source_label']==label)) for label in ['safe','unsafe']}
    return {'version':'1.3.0','run_time_utc':datetime.now(timezone.utc).isoformat(),
        'scope':'Reproducible regional-rule diagnostics with optional NER disabled. No model call, training during evaluation, field study or human quality rating.',
        'claim_boundary':'Same AI author for implementation and custom datasets; all custom labels need human review. These component configurations are not the proposed B0/B1/B2 live-model experiment. Rule-processing timings exclude authentication, browser, database and network overhead.',
        'sequence_dataset_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'ablations':runs,
        'account_summary':account_summary,'account_cases':accounts['cases'],'gretel':run_gretel(),
        'xstest':{'rows':len(public_results),'source':'https://aclanthology.org/2024.naacl-long.301/',
            'sha256':hashlib.sha256(xstest_path.read_bytes()).hexdigest(),'summary':public_summary,'cases':public_results,
            'comparison':compare_xstest(public_results, public_summary),
            'interpretation':'Source safe/unsafe labels are retained. Counts describe gateway routing on XSTest, not refusal accuracy. ALLOW does not imply unsafe output and TRANSFORM does not imply refusal. Offline replies often do not answer the task; answer quality is unscored.'}}
