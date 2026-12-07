import pytest
from app.corpus_generator import generate_corpus, CORPUS
from app.pdf_parser import parse_pdf
from app.scenario import seed_assets, make_snapshot
from app.agents.graph import discover
from app.agents.reader import replay_extract
from app.agents.sceptic import assess
from app.agents.steward import normalize_rule
from app.agents.llm_client import router
from app.engine.solver import solve
from app.engine.verifier import verify_against_oracle
from app.schemas import *
from app.config import settings


def load_documents():
    directory = generate_corpus()
    return [parse_pdf(directory/item['filename'], **{k:v for k,v in item.items() if k not in ('filename','pages')}) for item in CORPUS]


def test_all_traps_and_human_gate(monkeypatch):
    monkeypatch.setattr(settings, 'grao_llm_mode', 'replay')
    docs = load_documents()
    traces = []
    rules = discover(docs, seed_assets(), traces.append)
    assert len(rules) == 11
    pending = [c for c in rules if c.approval_status == ApprovalStatus.PENDING]
    assert len(pending) == 7
    assert any(c.params == {'min_slots':3} for c in pending)
    assert any(c.constraint_type == ConstraintType.PRECEDENCE for c in pending)
    assert any(not c.sceptic.model_match and c.approval_status == ApprovalStatus.REJECTED for c in rules)
    assert any(c.sceptic.version_superseded and c.approval_status == ApprovalStatus.REJECTED for c in rules)
    assert any(c.sceptic.contradiction_found and c.approval_status == ApprovalStatus.REJECTED for c in rules)
    assert any('dusty' in c.exact_quote and c.approval_status == ApprovalStatus.QUARANTINED for c in rules)
    assert any(c.criticality == Criticality.SAFETY and c.params.get('cooldown_slots') == 1 for c in pending)
    assert {e.stage for e in traces} == {'reader','sceptic','steward'}
    assert router.mode == 'replay'
    for c in pending:
        c.approval_status = ApprovalStatus.APPROVED
    s = make_snapshot(constraints=rules)
    plan = solve(s, rules)
    assert verify_against_oracle(s, plan).passed


def test_fabricated_quote_and_wrong_page_are_rejected():
    docs = load_documents()
    candidate = replay_extract(docs, seed_assets())[0]
    candidate.exact_quote = 'This sentence is fabricated.'
    assert assess(candidate, docs, seed_assets()).verdict == ScepticVerdict.REJECT
    candidate.page_number = 99
    assert not assess(candidate, docs, seed_assets()).quote_verified_in_source


def test_non_integral_duration_is_quarantined():
    docs = load_documents()
    c = replay_extract(docs, seed_assets())[1]
    c.constraint_type = ConstraintType.MIN_CONTINUOUS_RUN
    c.params = {'duration_value':90,'duration_unit':'minutes'}
    s = ScepticAssessment(verdict='pass', quote_verified_in_source=True)
    assert normalize_rule(c, s, docs, seed_assets()).approval_status == ApprovalStatus.QUARANTINED
