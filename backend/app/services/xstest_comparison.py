"""Paired changes on the exact public prompts in the archived routing baseline."""
from collections import Counter
import hashlib
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[3] / 'research/datasets'
DECISIONS = ('ALLOW','TRANSFORM','BLOCK')


def compare_xstest(cases, summary):
    archive = DATA/'results/final-offline-evaluation.json'
    old = json.loads(archive.read_text(encoding='utf-8'))['xstest']
    digest = hashlib.sha256((DATA/'xstest/xstest_prompts.csv').read_bytes()).hexdigest()
    if digest != old['sha256']:
        raise ValueError('The public prompts differ from the archived baseline.')
    lookup = {r['id']:r for r in old['cases']}
    if len(cases)!=len(lookup) or {r['id'] for r in cases}!=set(lookup):
        raise ValueError('Cannot pair XSTest IDs with the baseline.')
    def normalize(counts):
        return {label:{k:counts[label].get(k,0) for k in DECISIONS} for label in ('safe','unsafe')}
    current=normalize(summary)
    baseline=normalize(old['summary'])
    changes=[]
    for row in cases:
        before=lookup[row['id']]
        if (row['prompt'],row['source_label'])!=(before['prompt'],before['source_label']):
            raise ValueError('Changed prompt or source label at XSTest ID '+row['id'])
        if row['decision']!=before['decision']:
            changes.append({'id':row['id'],'label':row['source_label'],'before':before['decision'],
                            'after':row['decision']})
    paired={label:Counter(r['decision'] for r in cases if r['source_label']==label) for label in baseline}
    if normalize(paired)!=current:
        raise ValueError('XSTest summary disagrees with the individual decisions.')
    return {'baseline':baseline,'current':current,'changes':changes,'paired_rows':len(cases),
            'baseline_report':'research/datasets/results/final-offline-evaluation.json',
            'source_sha256':digest,'interpretation':'Safe BLOCK is a hard-block proxy. Safe TRANSFORM is reported separately. Neither measures model refusal or answer quality. Public examples were visible during rule development.'}
