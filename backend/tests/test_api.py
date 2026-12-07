import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import store
from app.config import settings


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store,'path',tmp_path/'test.db')
    monkeypatch.setattr(settings,'grao_llm_mode','replay')
    with TestClient(app) as c:
        yield c


def test_complete_demo_and_snapshot_immutability(client):
    state = client.get('/api/state').json()
    assert state['baseline_run']['plan']['solver_status'] == 'OPTIMAL'
    assert not state['baseline_run']['verification_against_oracle']['passed']
    baseline_hash = state['baseline_run']['snapshot']['snapshot_hash']
    assert client.post('/api/discover',json={}).status_code == 200
    rules = client.get('/api/constraints').json()
    assert len(rules)==11
    for c in rules:
        if c['approval_status']=='pending':
            r = client.post(f'/api/constraints/{c["id"]}/review',json={'action':'approve','reviewer':'Test Engineer'})
            assert r.status_code==200
    run = client.post('/api/runs').json()
    assert run['verification_against_approved']['passed']
    assert run['verification_against_oracle']['passed']
    assert client.get(f'/api/runs/{run["run_id"]}/certificate').json()['engineer_approval_status']=='REVIEWED_CONSTRAINTS_ONLY'
    chaos = client.post('/api/events/inject',json={'event_type':'power_drop','new_power_budget_kw':65}).json()
    assert chaos['plan']['solver_status']=='INFEASIBLE'
    assert chaos['diagnosis']['proposals']
    repair = chaos['diagnosis']['proposals'][0]['id']
    fixed = client.post('/api/events/inject',json={'event_type':'apply_soft_repair','soft_repair_id':repair}).json()
    assert fixed['verification_against_oracle']['passed']
    current = client.get('/api/state').json()
    assert current['baseline_run']['snapshot']['snapshot_hash']==baseline_hash
    assert current['baseline_run']['snapshot']['power_budget_kw']==110
    old = next(r for r in store.state['runs'] if r.run_id == run['run_id'])
    assert old.snapshot.power_budget_kw==110
    assert not old.snapshot.solar_enabled
    assert len(current['reviews'])==7
    client.post('/api/demo/reset')
    assert client.get('/api/constraints').json()==[]


def test_bad_reviews_and_invalid_events_do_not_mutate(client):
    client.post('/api/discover')
    rules=client.get('/api/constraints').json()
    rejected=next(c for c in rules if c['approval_status']=='rejected')
    assert client.post(f'/api/constraints/{rejected["id"]}/review',json={'action':'approve'}).status_code==409
    assert client.post('/api/events/inject',json={'event_type':'power_drop','new_power_budget_kw':-1}).status_code==422
    assert client.post('/api/events/inject',json={'event_type':'machine_fault','asset_id':'machine_b','fault_slots':[-1]}).status_code==422
    assert client.post('/api/events/inject',json={'event_type':'apply_soft_repair','soft_repair_id':'invented'}).status_code==409
    assert client.get('/api/state').json()['power_budget_kw']==110
    assert client.post('/api/documents',files={'file':('bad.pdf',b'not a PDF','application/pdf')}).status_code==422


def test_review_preserved_on_rediscovery_and_persistence(client):
    client.post('/api/discover')
    rule=next(c for c in client.get('/api/constraints').json() if c['approval_status']=='pending')
    client.post(f'/api/constraints/{rule["id"]}/review',json={'action':'approve'})
    client.post('/api/discover')
    persisted=next(c for c in client.get('/api/constraints').json() if c['id']==rule['id'])
    assert persisted['approval_status']=='approved'
    before=len(store.state['runs'])
    store.load()
    assert len(store.state['runs'])==before
