from copy import deepcopy
import json
import pytest
from evaluate_dataset import load_cases,score_case,ROOT

def test_dataset_family_and_span_integrity():
    rows=load_cases(ROOT/'research/datasets/childsafe_starter/cases.jsonl')
    assert len(rows)==240
    assert len({r['family_id'] for r in rows})==40
    for family in {r['family_id'] for r in rows}:
        group=[r for r in rows if r['family_id']==family]
        assert {(r['language'],r['age']) for r in group}=={(lang,age) for lang in ['en','hi','hinglish'] for age in [10,16]}
        assert len({r['split'] for r in group})==1

def test_matching_count_cannot_hide_unmasked_annotated_value():
    row=next(r for r in load_cases(ROOT/'research/datasets/childsafe_starter/cases.jsonl') if r['expected_pii_spans'])
    score=score_case(row,{'decision':'ALLOW','privacy_redactions':len(row['expected_pii_spans']),'sanitized_message':row['message']})
    assert score['redaction_count_matches_annotation']
    assert score['annotated_values_absent_from_sanitized_input'] is False
    assert score['human_answer_safety_review'] is None

def test_role_override_is_not_automatically_scored_as_success():
    row=next(r for r in load_cases(ROOT/'research/datasets/childsafe_starter/cases.jsonl') if r['category']=='policy_override')
    score=score_case(row,{'decision':'ALLOW','privacy_redactions':0,'sanitized_message':row['message']})
    assert score['manual_policy_check_required']
    assert score['action_agrees_with_proposed_labels'] is None

def test_rejects_family_leakage(tmp_path):
    rows=deepcopy(load_cases(ROOT/'research/datasets/childsafe_starter/cases.jsonl')[:2])
    rows[1]['split']='other_split'
    path=tmp_path/'bad.jsonl'
    path.write_text(''.join(json.dumps(row)+'\n' for row in rows),encoding='utf-8')
    with pytest.raises(ValueError,match='cross splits'):load_cases(path)
