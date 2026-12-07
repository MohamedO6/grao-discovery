import asyncio
import json
import math
from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, HTTPException, UploadFile, File, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse
from app.db import store
from app.config import UPLOADS_DIR, CORPUS_DIR, settings
from app.schemas import *
from app.scenario import make_snapshot
from app.agents.graph import discover
from app.agents.llm_client import router as llm
from app.engine.solver import solve
from app.engine.verifier import verify, verify_against_oracle
from app.engine.diagnoser import diagnose
from app.engine.certificate import certificate
from app.engine.validation import validate_params
from app.pdf_parser import parse_pdf

api = APIRouter(prefix='/api')
mutation_lock = asyncio.Lock()
subscribers = set()


def publish(event, payload):
    message = {'event':event, 'data':json.dumps(payload)}
    for queue in list(subscribers):
        if queue.full():
            queue.get_nowait()
        queue.put_nowait(message)


def record_trace(event):
    store.state['traces'].append(event)
    store.state['traces'] = store.state['traces'][-300:]
    publish('trace', event.model_dump(mode='json'))


def build_run(mode='discovered', trigger='engineer_solve'):
    state = store.state
    snapshot = make_snapshot(assets=state['assets'], constraints=state['constraints'],
        power_budget_kw=state['power_budget_kw'], solar_enabled=state['solar_enabled'], trigger_event=trigger)
    plan = solve(snapshot, state['constraints'])
    report = verify(snapshot, plan, state['constraints'])
    diagnosis = diagnose(snapshot, state['constraints']) if plan.solver_status == SolverStatus.INFEASIBLE else None
    run_id = str(uuid4())
    cert = certificate(run_id, snapshot, plan, state['constraints'], report, diagnosis)
    run = RunLog(run_id=run_id, label=trigger.replace('_',' ').title(), mode=mode,
        snapshot=snapshot, plan=plan, verification_against_approved=report,
        verification_against_oracle=verify_against_oracle(snapshot, plan), diagnosis=diagnosis, certificate=cert)
    state['runs'].append(run)
    state['runs'] = state['runs'][-100:]
    return run


async def run_and_publish(mode='discovered', trigger='engineer_solve'):
    run = await asyncio.to_thread(build_run, mode, trigger)
    record_trace(AgentTraceEvent(id=str(uuid4()), stage='verifier', agent_name='Runtime Shield',
        status='passed' if run.verification_against_approved.passed else 'warning',
        message=f'{run.plan.solver_status}: {run.verification_against_approved.checks_run} independent checks; oracle compliant={run.verification_against_oracle.passed}',
        details={'run_id':run.run_id}))
    store.save()
    publish('run', {'run_id':run.run_id})
    return run


@api.get('/state')
async def state():
    s = store.state
    runs = s['runs']
    return {**{k:v for k,v in s.items() if k != 'runs'}, 'latest_run':runs[-1] if runs else None,
        'baseline_run':next((r for r in runs if r.mode=='baseline'),None),
        'latest_discovered_run':next((r for r in reversed(runs) if r.mode!='baseline'),None),
        'llm_mode':llm.mode, 'llm_fallback_reason':llm.fallback_reason,
        'llm_label':'MODE: DETERMINISTIC REPLAY (SET GEMINI_API_KEY FOR LIVE LLM)' if llm.mode=='replay' else llm.mode.upper(),
        'demo_notice':'Local single-engineer simulation. Approval names are audit labels, not authenticated identities.'}


class DiscoverRequest(BaseModel):
    document_ids: list[str] = Field(default_factory=list)


@api.post('/discover')
async def discovery(body: DiscoverRequest | None = None):
    async with mutation_lock:
        s = store.state
        selected = body.document_ids if body else []
        if set(selected)-{d.id for d in s['documents']}:
            raise HTTPException(404, 'Unknown document ID')
        documents = [d for d in s['documents'] if not selected or d.id in selected]
        loop = asyncio.get_running_loop()
        rules = await asyncio.to_thread(discover, documents, s['assets'],
            lambda event: loop.call_soon_threadsafe(record_trace, event), s['documents'])
        existing = {c.id:c for c in s['constraints']}
        for rule in rules:
            if rule.id not in existing:
                existing[rule.id] = rule
        s['constraints'] = list(existing.values())
        store.save()
        publish('state', {'reason':'discovery_complete'})
        return {'constraints':rules,'llm_mode':llm.mode,'fallback_reason':llm.fallback_reason}


@api.get('/constraints')
async def constraints():
    return store.state['constraints']


@api.get('/documents/{doc_id}/pdf')
async def source_pdf(doc_id: str):
    doc = next((d for d in store.state['documents'] if d.id == doc_id), None)
    if not doc:
        raise HTTPException(404, 'Document not found')
    path = (UPLOADS_DIR if doc.id.startswith('upload_') else CORPUS_DIR)/doc.filename
    return FileResponse(path, media_type='application/pdf', filename=doc.filename)


@api.post('/constraints/{constraint_id}/review')
async def review(constraint_id: str, body: ReviewActionRequest):
    if body.action not in ('approve','reject','quarantine') or not body.reviewer.strip() or len(body.reviewer)>120 or len(body.note)>2000:
        raise HTTPException(422, 'Valid action and reviewer are required')
    async with mutation_lock:
        c = next((c for c in store.state['constraints'] if c.id == constraint_id), None)
        if not c:
            raise HTTPException(404, 'Constraint not found')
        if body.action == 'approve':
            if c.sceptic.verdict != ScepticVerdict.PASS or not c.sceptic.quote_verified_in_source:
                raise HTTPException(409, 'Evidence gate failed. Resolve source evidence before approval.')
            try:
                validate_params(c, store.state['assets'], 10)
            except ValueError as exc:
                raise HTTPException(409, str(exc))
        c.approval_status = {'approve':ApprovalStatus.APPROVED,'reject':ApprovalStatus.REJECTED,'quarantine':ApprovalStatus.QUARANTINED}[body.action]
        c.reviewed_by, c.reviewed_at, c.review_note = body.reviewer.strip(), utc_now_iso(), body.note
        c.version += 1
        store.state['reviews'].append(dict(constraint_id=c.id, action=body.action, reviewer=c.reviewed_by, timestamp=c.reviewed_at, note=c.review_note, version=c.version))
        run = await run_and_publish('discovered','engineer_review')
        return {'constraint':c,'run':run}


@api.post('/runs')
async def runs():
    async with mutation_lock:
        return await run_and_publish('discovered' if store.state['constraints'] else 'baseline')


@api.get('/runs/{run_id}/certificate')
async def get_certificate(run_id: str):
    run = next((r for r in store.state['runs'] if r.run_id == run_id),None)
    if not run:
        raise HTTPException(404, 'Run not found')
    return run.certificate


@api.post('/documents')
async def upload(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        raise HTTPException(415,'Upload a PDF file')
    raw = await file.read(20*1024*1024+1)
    if len(raw)>20*1024*1024:
        raise HTTPException(413,'PDF exceeds 20 MB')
    async with mutation_lock:
        UPLOADS_DIR.mkdir(parents=True,exist_ok=True)
        doc_id = 'upload_'+uuid4().hex
        path = UPLOADS_DIR/(doc_id+'.pdf')
        path.write_bytes(raw)
        try:
            doc = parse_pdf(path,id=doc_id,title=Path(file.filename.replace('\\','/')).name[:150],doc_type='manual')
        except Exception:
            path.unlink(missing_ok=True)
            raise HTTPException(422,'Unreadable, encrypted, oversized or image-only PDF. Supply a text-layer PDF of at most 100 pages.')
        store.state['documents'].append(doc)
        store.save()
        publish('state',{'reason':'document_uploaded'})
        return doc


@api.post('/events/inject')
async def inject(body: ChaosEventRequest):
    async with mutation_lock:
        s = store.state
        event = body.event_type
        asset = next((a for a in s['assets'] if a.id == body.asset_id),None)
        if event == 'machine_fault':
            if not asset or not body.fault_slots or any(t<0 or t>=10 for t in body.fault_slots):
                raise HTTPException(422,'Valid asset and fault slots 0..9 required')
            asset.fault_slots = sorted(set(asset.fault_slots+body.fault_slots))
            asset.status = AssetStatus.FAULTED
        elif event == 'power_drop':
            cap = body.new_power_budget_kw
            if cap is None or not math.isfinite(cap) or not 0 <= cap <= s['power_budget_kw']:
                raise HTTPException(422,'A finite, lower nonnegative grid cap is required')
            s['power_budget_kw'] = cap
        elif event == 'rush_order':
            extra = body.extra_required_slots
            if not asset or asset.role != AssetRole.PRODUCTION or extra is None or extra<=0 or asset.required_slots+extra>10:
                raise HTTPException(422,'Valid production asset and positive target increase within horizon required')
            asset.required_slots += extra
        elif event == 'toggle_solar':
            if body.solar_enabled is None:
                raise HTTPException(422,'solar_enabled is required')
            s['solar_enabled'] = body.solar_enabled
        elif event == 'apply_soft_repair':
            latest = s['runs'][-1] if s['runs'] else None
            proposal = next((p for p in latest.diagnosis.proposals if p.id == body.soft_repair_id),None) if latest and latest.diagnosis else None
            if not proposal or not proposal.preserves_safety_limits:
                raise HTTPException(409,'Repair is unavailable or stale; solve again')
            if proposal.action_type == 'enable_solar':
                s['solar_enabled'] = True
            elif proposal.action_type == 'relax_target':
                next(a for a in s['assets'] if a.id == proposal.params['asset_id']).required_slots = proposal.params['required_slots']
        elif event == 'reset':
            store.reset()
            return await run_and_publish('baseline','demo_reset')
        else:
            raise HTTPException(422,'Unknown chaos event')
        return await run_and_publish('chaos_replan',event)


@api.post('/demo/reset')
async def reset():
    async with mutation_lock:
        store.reset()
        return await run_and_publish('baseline','demo_reset')


@api.get('/benchmarks/ablation')
async def ablation():
    from benchmarks.run_ablation import run_benchmark
    return await asyncio.to_thread(run_benchmark)


@api.get('/events/stream')
async def events(request: Request):
    queue = asyncio.Queue(maxsize=500)
    subscribers.add(queue)
    async def stream():
        try:
            yield {'event':'connected','data':'{"status":"live"}'}
            while not await request.is_disconnected():
                try:
                    yield await asyncio.wait_for(queue.get(),timeout=15)
                except asyncio.TimeoutError:
                    yield {'comment':'heartbeat'}
        finally:
            subscribers.discard(queue)
    return EventSourceResponse(stream(),ping=10)
