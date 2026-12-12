"""Offline diagnostics for the AI-authored starter, not a model safety benchmark.

Uses only development rows by default. The original public datasets keep their
own tasks/labels and are deliberately not mapped into gateway action labels.
"""
import os
os.environ['OPENAI_API_KEY']=''
import argparse
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.services import llm_service
from app.services.dataset import load_cases, score_case, case_result, summarize_results

ROOT=Path(__file__).resolve().parent.parent
llm_service.OPENAI_API_KEY=''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset',type=Path,default=ROOT/'research/datasets/childsafe_starter/cases.jsonl')
    parser.add_argument('--split',choices=['development','validation_candidate','test_candidate','all'],default='development')
    parser.add_argument('--limit',type=int)
    parser.add_argument('--output',type=Path,default=ROOT/'research/datasets/results/starter-development.json')
    args=parser.parse_args()
    rows=load_cases(args.dataset)
    rows=[row for row in rows if args.split=='all' or row['split']==args.split]
    if args.limit is not None:
        if args.limit<1:parser.error('--limit must be positive')
        rows=rows[:args.limit]
    if not rows:parser.error('No cases selected')
    results=[]
    with TestClient(app) as client:
        for row in rows:
            response=client.post('/api/v1/safety/check',json={key:row[key] for key in ['message','age','role']})
            response.raise_for_status()
            actual=response.json()
            results.append(case_result(row,actual))
    summary=summarize_results(results)
    report={'run_time_utc':datetime.now(timezone.utc).isoformat(),'mode':'offline, credentials disabled; no live LLM calls','python':platform.python_version(),'prototype_version':'0.4.0','dataset_version':'childsafe-starter-0.1','split':args.split,'label_status':'AI-proposed, awaiting human review','claim_boundary':'Counts describe development diagnostics. Not general safety accuracy, a blind held-out test or validated usefulness. Related translations and age variants are not independent.','summary':summary,'cases':results}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary))
    print('Saved offline development diagnostics. Human label and answer review are still required.')

if __name__=='__main__':main()
