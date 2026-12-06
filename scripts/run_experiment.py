"""Run real local-model paired experiments and preserve all output traces.

Automatic scores are provisional text matches; manually review labels,
relationships, contradictions and ordering against ground truth before reporting.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
import re
import statistics
from datetime import datetime
from pathlib import Path
from src.agent.enhancement import NUMBER

ROOT=Path(__file__).resolve().parents[1]


def grade(case, trace):
    answer=trace.get('answer','')
    numbers=[float(m.group().replace(',','')) for m in NUMBER.finditer(answer)]
    checks=[]
    for c in case['checks']:
        number_ok=any(abs(n-c['value'])<=max(c['tolerance'],1e-9) for n in numbers)
        terms_ok=all(re.search(r'(?<![A-Za-z0-9_])'+re.escape(t)+r'(?![A-Za-z0-9_])',answer,re.I) for t in c['terms'])
        checks.append({'label':c['label'],'expected':c['value'],'number_match':number_ok,'terms_match':terms_ok,'match':number_ok and terms_ok})
    num=sum(x['number_match'] for x in checks); complete=sum(x['match'] for x in checks)
    return {'status':trace.get('status','missing_trace'), 'task_match':int(complete==len(checks) and trace.get('status')=='completed'),
            'numeric_matches':num,'subtask_matches':complete,'expected_count':len(checks),
            'tool_calls':trace.get('tool_executions',0),'tool_success':trace.get('successful_tools',0),
            'llm_calls':trace.get('llm_request_attempts',0),'latency_s':trace.get('elapsed_seconds'),
            'reflection_rounds':trace.get('reflection_rounds',0),'checks':checks,'answer':answer}


def summarize(rows):
    n=len(rows)
    denom=sum(x['expected_count'] for x in rows); calls=sum(x['tool_calls'] for x in rows)
    times=[x['latency_s'] for x in rows if x['latency_s'] is not None]
    pct=lambda a,b:round(100*a/b,2) if b else None
    return {'cases':n,'provisional_task_success_pct':pct(sum(x['task_match'] for x in rows),n),
            'provisional_numerical_accuracy_pct':pct(sum(x['numeric_matches'] for x in rows),denom),
            'provisional_completeness_pct':pct(sum(x['subtask_matches'] for x in rows),denom),
            'tool_success_pct':pct(sum(x['tool_success'] for x in rows),calls),
            'average_latency_s':round(statistics.mean(times),3) if times else None,'measured_latency_cases':len(times),
            'average_llm_calls':round(sum(x['llm_calls'] for x in rows)/n,3) if n else None,
            'completed_but_auto_failed':sum(x['status']=='completed' and not x['task_match'] for x in rows)}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--mode',choices=['baseline','enhanced','both'],default='both')
    p.add_argument('--case',nargs='+',help='Optional case IDs, e.g. T01 T07')
    p.add_argument('--out',type=Path,default=None)
    args=p.parse_args()
    cases=json.loads((ROOT/'data/test_cases.json').read_text(encoding='utf-8'))
    if args.case:
        wanted=set(args.case); cases=[c for c in cases if c['id'] in wanted]
        if {c['id'] for c in cases}!=wanted: p.error('unknown case ID')
    out=args.out or ROOT/'logs'/('experiment_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    modes=['baseline','enhanced'] if args.mode=='both' else [args.mode]
    from src.cli import main as cli
    from src.config import AppConfig
    config=AppConfig.from_env()
    manifest={'model':config.model,'num_ctx':config.num_ctx,'temperature':0,'num_predict':512,
              'max_tool_calls':config.max_tool_calls,'timeout':config.llm_timeout_seconds,'retries':config.llm_max_retries,
              'cases':[c['id'] for c in cases],'modes':modes,'note':'Real local inference. Scores are provisional; inspect review.csv.'}
    mf=out/'manifest.json'
    if mf.exists():
        if json.loads(mf.read_text(encoding='utf-8'))!=manifest: p.error('output directory has different configuration; use new --out')
    else: mf.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    # Alternate group order on successive cases to reduce systematic warm-up effects.
    rows=[]
    for i,case in enumerate(cases):
        order=modes if i%2==0 else modes[::-1]
        for mode in order:
            trace_path=out/f'{case["id"]}_{mode}.json'
            print(f'\n=== {case["id"]} / {mode} ===',flush=True)
            if not trace_path.exists():
                rc=cli(['--mode',mode,'--csv',str(ROOT/'data'/case['dataset']),'--question',case['question'],'--trace-file',str(trace_path)])
                if not trace_path.exists(): print(f'No trace, exit={rc}; counted as failed; rerun to retry infrastructure failure.',flush=True)
            trace=json.loads(trace_path.read_text(encoding='utf-8')) if trace_path.exists() else {}
            rows.append({'case_id':case['id'],'mode':mode,**grade(case,trace)})
            (out/'results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    fields=['case_id','mode','status','task_match','numeric_matches','subtask_matches','expected_count','tool_calls','tool_success','llm_calls','latency_s','reflection_rounds','answer']
    with (out/'comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); writer.writeheader();writer.writerows(rows)
    # Never overwrite a previously edited manual-review sheet on resume.
    review_path=out/'review.csv'
    if not review_path.exists():
        with review_path.open('w',encoding='utf-8-sig',newline='') as f:
            fields2=['case_id','mode','expected_count','task_success','numerical_correct','subtasks_correct','reviewed','notes','expected','answer']
            w=csv.DictWriter(f,fieldnames=fields2);w.writeheader()
            for row in rows:
                w.writerow({'case_id':row['case_id'],'mode':row['mode'],'expected_count':row['expected_count'],
                            'task_success':row['task_match'],'numerical_correct':row['numeric_matches'],'subtasks_correct':row['subtask_matches'],
                            'reviewed':'no','notes':'','expected':json.dumps(row['checks'],ensure_ascii=False),'answer':row['answer']})
    summary={m:summarize([r for r in rows if r['mode']==m]) for m in modes}
    (out/'summary_provisional.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2)); print('Output:',out)

if __name__=='__main__': main()
