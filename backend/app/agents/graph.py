from typing import TypedDict
from uuid import uuid4
from langgraph.graph import StateGraph, START, END
from app.agents.llm_client import router
from app.agents.sceptic import assess
from app.agents.steward import normalize_rule
from app.schemas import AgentTraceEvent


class DiscoveryState(TypedDict, total=False):
    documents: list
    context_documents: list
    assets: list
    candidates: list
    assessments: list
    constraints: list
    emit: object


def trace(state, stage, status, message, **details):
    event = AgentTraceEvent(id=str(uuid4()), stage=stage, agent_name=stage.title(), status=status, message=message, details=details)
    callback = state.get('emit')
    if callback:
        callback(event)


def read_node(state):
    candidates = router.extract(state['documents'], state['assets'])
    for c in candidates:
        trace(state, 'reader', 'info', c.title, source_doc_id=c.source_doc_id, page_number=c.page_number, exact_quote=c.exact_quote, mode=router.mode)
    return {'candidates':candidates}


def sceptic_node(state):
    assessments = []
    for c in state['candidates']:
        assessment = assess(c, state.get('context_documents',state['documents']), state['assets'])
        assessments.append(assessment)
        trace(state, 'sceptic', 'rejected' if assessment.verdict.value == 'reject' else 'passed' if assessment.verdict.value == 'pass' else 'warning', assessment.sceptic_notes,
            source_doc_id=c.source_doc_id, exact_quote=c.exact_quote, **assessment.model_dump(mode='json'))
    return {'assessments':assessments}


def steward_node(state):
    rules = []
    for c, a in zip(state['candidates'], state['assessments']):
        rule = normalize_rule(c, a, state.get('context_documents',state['documents']), state['assets'])
        rules.append(rule)
        trace(state, 'steward', rule.approval_status.value if rule.approval_status.value != 'pending' else 'warning', rule.steward_notes, constraint_id=rule.id, approval_status=rule.approval_status.value)
    return {'constraints':rules}


builder = StateGraph(DiscoveryState)
builder.add_node('reader', read_node)
builder.add_node('sceptic', sceptic_node)
builder.add_node('steward', steward_node)
builder.add_edge(START, 'reader')
builder.add_edge('reader', 'sceptic')
builder.add_edge('sceptic', 'steward')
builder.add_edge('steward', END)
discovery_graph = builder.compile()


def discover(documents, assets, emit=None, context_documents=None):
    return discovery_graph.invoke({'documents':documents, 'context_documents':context_documents or documents, 'assets':assets, 'emit':emit})['constraints']
