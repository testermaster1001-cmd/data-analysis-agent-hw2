import pytest
from src.agent.enhancement import prepare_call, parse_review, unsupported_numbers, evidence_from_trace
from src.data import operations as ops


def test_registry_repairs_unique_missing_source(sales_store):
    out=ops.group_and_aggregate(sales_store,['Category'],'Revenue','sum')
    args={'column':'Revenue_sum','top_n':1,'direction':'desc'}
    actual,error,repair=prepare_call(args,sales_store.registry(),[])
    assert actual['source_id']==out['result_id']
    assert 'source_id' not in args
    assert error is None and repair=='UNIQUE_COMPATIBLE_SOURCE'
    assert ops.sort_and_rank(sales_store,**actual)['rows'][0]['Category']=='Tech'


def test_ambiguous_source_never_guessed(sales_store):
    ops.filter_data(sales_store,'Category','eq','Tech')
    args,error,repair=prepare_call({'column':'Revenue'},sales_store.registry(),[])
    assert error['code']=='SOURCE_ID_REQUIRED' and repair is None
    assert set(error['candidate_sources'])=={'dataset','result_001'}


def test_explicit_wrong_source_not_rewritten(sales_store):
    ops.group_and_aggregate(sales_store,['Category'],'Revenue','sum')
    args,error,repair=prepare_call({'source_id':'dataset','column':'Revenue_sum'},sales_store.registry(),[])
    assert args['source_id']=='dataset' and repair is None
    assert error['code']=='COLUMN_NOT_FOUND' and error['candidate_sources']==['result_001']


def test_repeat_failure(sales_store):
    registry=sales_store.registry(); args={'source_id':'dataset','column':'Revenue','operation':'mean'}
    actual,error,_=prepare_call(args,registry,[{'args':args,'registry':registry}])
    assert error['code']=='DUPLICATE_FAILED_CALL'


def test_review_rejects_invalid_evidence():
    assert parse_review('{"verdict":"pass","evidence":[1],"feedback":"ok"}',[])['verdict']=='revise'
    assert parse_review('bad JSON',[])['verdict']=='revise'


def test_number_verification_rounding_and_unseen_value():
    e=[{'id':1,'result':{'ok':True,'data':{'value':807.142857,'valid_count':14}}}]
    assert unsupported_numbers('平均 807.14（14 筆）',e,[1])==[]
    assert unsupported_numbers('平均 900',e,[1])==['900']
    assert unsupported_numbers('1. 平均 807.14',e,[1])==[]


def test_evidence_indices_include_failures():
    e=evidence_from_trace([{'event':'plan'}, {'event':'observation','result':{'ok':False}},
                           {'event':'observation','result':{'ok':True}}])
    assert [x['id'] for x in e]==[1,2]
    assert parse_review('{"verdict":"pass","evidence":[2],"feedback":"ok"}',e)['verdict']=='pass'
    assert parse_review('{"verdict":"pass","evidence":[1],"feedback":"ok"}',e)['verdict']=='revise'
