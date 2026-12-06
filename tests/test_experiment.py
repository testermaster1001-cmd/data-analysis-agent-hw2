import json
from pathlib import Path
from scripts.generate_ground_truth import cases
from scripts.run_experiment import grade, summarize

def test_ground_truth_manifest():
    records=cases()
    path=Path(__file__).resolve().parents[1]/'data/test_cases.json'
    assert json.loads(path.read_text(encoding='utf-8'))==records
    assert len(records)==10 and len({r['id'] for r in records})==10
    assert records[0]['checks'][0]['value']==807.1428571428571
    assert [x['value'] for x in records[6]['checks']]==[6000,2800]

def test_pilot_scoring():
    records=cases()
    assert grade(records[0],{'status':'completed','answer':'平均 807.14'})['task_match']==1
    r=grade(records[6],{'status':'completed','answer':'無法分析'})
    assert r['task_match']==0 and r['subtask_matches']==0
    assert summarize([r])['provisional_task_success_pct']==0

def test_no_completed_no_success():
    assert grade(cases()[0],{'status':'unverified','answer':'807.14'})['task_match']==0
