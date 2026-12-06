"""Aggregate manually checked scores; refuse to call unchecked rows final."""
import argparse,csv,json
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args()
    with (a.directory/'review.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    if not rows or any(r['reviewed'].strip().lower()!='yes' for r in rows): p.error('Mark all reviewed rows yes only after verifying answers against expected values, labels and conditions.')
    initial=json.loads((a.directory/'summary_provisional.json').read_text(encoding='utf-8'))
    seen=set()
    for r in rows:
        key=(r['mode'],r['case_id']); n=int(r['expected_count']); t=int(r['task_success']); v=int(r['numerical_correct']); c=int(r['subtasks_correct'])
        if key in seen or t not in (0,1) or not 0<=c<=v<=n or (t and c!=n): p.error('Invalid score / duplicate: '+str(key))
        seen.add(key)
    result={}
    for mode, old in initial.items():
        group=[r for r in rows if r['mode']==mode]
        if len(group)!=old['cases']: p.error('Row count mismatch')
        denom=sum(int(r['expected_count']) for r in group)
        result[mode]={k:v for k,v in old.items() if not k.startswith('provisional_') and k!='completed_but_auto_failed'}
        result[mode].update({'task_success_pct':round(100*sum(int(r['task_success']) for r in group)/len(group),2),
          'numerical_accuracy_pct':round(100*sum(int(r['numerical_correct']) for r in group)/denom,2),
          'completeness_pct':round(100*sum(int(r['subtasks_correct']) for r in group)/denom,2)})
    (a.directory/'summary_reviewed.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8'); print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__': main()
