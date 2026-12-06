import pytest
pytest.importorskip('langgraph')
pytest.importorskip('langchain_core')
from langchain_core.messages import AIMessage
from src.agent.graph import build_graph, run_analysis
from src.agent.tools import build_tools
from src.llm.reliability import RetryPolicy

class Fake:
    def __init__(self, answers): self.answers=iter(answers)
    def bind_tools(self, tools): return self
    def invoke(self, messages): return next(self.answers)

def call(name,args,i):
    return AIMessage(content='',tool_calls=[{'name':name,'args':args,'id':str(i)}])

def msg(text): return AIMessage(content=text)

def test_explicit_schema(sales_store):
    for tool in build_tools(sales_store,explicit_source=True):
        assert 'source_id' in tool.args_schema.model_json_schema()['required']
    for tool in build_tools(sales_store):
        assert 'source_id' not in tool.args_schema.model_json_schema().get('required',[])

def test_enhanced_multistep_missing_source(sales_store):
    llm=Fake([msg('group then rank'),call('group_and_aggregate',{'group_columns':['Category'],'metric':'Revenue','operation':'sum'},1),
              call('sort_and_rank',{'column':'Revenue_sum','direction':'desc','top_n':1},2),msg('Tech 6000'),
              msg('{"verdict":"pass","evidence":[2],"feedback":"ok"}')])
    output=run_analysis(build_graph(llm,sales_store,mode='enhanced'),sales_store,'最高類別總營收？')
    assert output['status']=='completed' and output['successful_tools']==2
    assert any(e.get('repair')=='UNIQUE_COMPATIBLE_SOURCE' and e.get('effective_args',{}).get('source_id')=='result_001' for e in output['trace'])

def test_reflection_detects_wrong_value_then_refines(sales_store):
    llm=Fake([msg('mean'),call('calculate_statistics',{'source_id':'dataset','column':'Revenue','operation':'mean'},1),
              msg('平均 999'),msg('{"verdict":"pass","evidence":[1],"feedback":"ok"}'),
              msg('平均 807.14'),msg('{"verdict":"pass","evidence":[1],"feedback":"ok"}')])
    out=run_analysis(build_graph(llm,sales_store,mode='enhanced'),sales_store,'平均營收？')
    assert out['status']=='completed' and out['answer']=='平均 807.14'
    assert out['reflection_rounds']==2 and any(e.get('unsupported_numbers')==['999'] for e in out['trace'])

def test_bounded_failure(sales_store):
    answers=[msg('mean'),call('calculate_statistics',{'source_id':'dataset','column':'Revenue','operation':'mean'},1)]
    for _ in range(3): answers += [msg('平均 999'), msg('{"verdict":"pass","evidence":[1],"feedback":"ok"}')]
    out=run_analysis(build_graph(Fake(answers),sales_store,mode='enhanced',retry_policy=RetryPolicy(max_retries=0)),sales_store,'平均營收？')
    assert out['status']=='unverified' and out['reflection_rounds']==3
    assert sum(e['event']=='refinement' for e in out['trace'])==2
