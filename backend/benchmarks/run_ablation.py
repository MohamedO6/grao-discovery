"""Measured synthetic replay ablation. No live-LLM quality claims."""
import json
import sys
from pathlib import Path
from time import perf_counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.schemas import *
from app.scenario import seed_assets, make_snapshot, oracle_constraints
from app.agents.reader import replay_extract
from app.agents.sceptic import assess
from app.agents.steward import normalize_rule
from app.engine.solver import solve
from app.engine.verifier import verify_against_oracle, verify
from app.corpus_generator import CORPUS, generate_corpus
from app.pdf_parser import parse_pdf


def fixture_documents(f):
    primary = Document(id=f['id'],filename=f['id']+'.pdf',title=f['id'],doc_type='sop',effective_date='2025-01-01',sha256='fixture',pages=[DocumentPage(page_number=1,text=f['text'])])
    docs = [primary]
    if f['category'] == 'superseded':
        docs.append(Document(id='new_'+f['id'],filename='ecn.pdf',title='ECN fixture',doc_type='ecn',effective_date='2026-01-01',supersedes_doc_id=primary.id,sha256='fixture',pages=[DocumentPage(page_number=1,text='This ECN supersedes all earlier operating instructions.')]))
    if f['category'] == 'contradiction':
        docs.append(Document(id='lock_'+f['id'],filename='mwo.pdf',title='Authoritative MWO',doc_type='maintenance',sha256='fixture',pages=[DocumentPage(page_number=1,text='Thermal Curing C TC-900 is LOCKED OUT from 11:00 to 13:00.')]))
    return docs


def run_benchmark():
    fixtures = json.loads(Path(__file__).with_name('corpus_fixtures.json').read_text())
    rows = []
    directory = generate_corpus()
    corpus = [parse_pdf(directory/d['filename'], **{k:v for k,v in d.items() if k not in ('filename','pages')}) for d in CORPUS]
    assets = seed_assets()
    candidates = replay_extract(corpus, assets)
    clean_rules = [normalize_rule(c,assess(c,corpus,assets),corpus,assets) for c in candidates]
    for mode, name in [('baseline','Fixed Baseline'),('single','Single Extractor + Solver'),('grao','GRAO Discovery + Shield'),('oracle','Engineer Oracle')]:
        began = perf_counter()
        tp = fp = fn = rejected_traps = 0
        for f in fixtures:
            docs = fixture_documents(f)
            extracted = replay_extract([docs[0]],assets)
            if mode == 'baseline':
                accepted = False
            elif mode == 'oracle':
                accepted = f['expected']
            elif mode == 'single':
                accepted = bool(extracted)
            else:
                accepted = any(normalize_rule(c,assess(c,docs,assets),docs,assets).approval_status == ApprovalStatus.PENDING for c in extracted)
            tp += bool(accepted and f['expected'])
            fp += bool(accepted and not f['expected'])
            fn += bool(not accepted and f['expected'])
            rejected_traps += bool(not accepted and not f['expected'])
        if mode == 'baseline':
            rules = []
        elif mode == 'oracle':
            rules = oracle_constraints()
        elif mode == 'single':
            # Conversion is shared, but every extraction bypasses Sceptic/HIL admission.
            rules = [normalize_rule(c,ScepticAssessment(verdict='pass',quote_verified_in_source=True),corpus,assets) for c in candidates]
            for c in rules:
                c.approval_status = ApprovalStatus.APPROVED
        else:
            rules = [c.model_copy(deep=True) for c in clean_rules if c.approval_status == ApprovalStatus.PENDING]
            for c in rules:
                c.approval_status = ApprovalStatus.APPROVED
                c.reviewed_by, c.reviewed_at = 'Labelled benchmark engineer simulation', utc_now_iso()
        unapproved = sum(c.criticality == Criticality.SAFETY and not c.reviewed_by for c in rules) if mode != 'oracle' else 0
        executable, violations, solver_status = False, None, 'MODEL_INVALID'
        try:
            snapshot = make_snapshot(constraints=rules)
            plan = solve(snapshot,rules)
            executable = verify(snapshot,plan,rules).passed
            solver_status = plan.solver_status.value
            violations = len(verify_against_oracle(snapshot,plan).violations) if executable else None
        except ValueError:
            pass
        rows.append(dict(mode=mode, name=name, precision=round(tp/(tp+fp),4) if tp+fp else 0,
            recall=round(tp/(tp+fn),4) if tp+fn else 0, trap_rejection_rate=round(100*rejected_traps/12,2),
            unapproved_critical_admissions=unapproved, executable_first_time_rate=100 if executable else 0,
            oracle_hard_constraint_violations=violations, avg_latency_ms=round((perf_counter()-began)*1000/len(fixtures),2),
            solver_status=solver_status, true_positives=tp,false_positives=fp,false_negatives=fn))
    return dict(benchmark_mode='deterministic_replay', fixture_count=len(fixtures), rows=rows,
        methodology='18 labelled synthetic extraction fixtures; each mode sees identical evidence. Separate full-corpus schedule execution is checked against independent engineer rules. Single Extractor is a deterministic proxy for ungated single-LLM extraction, not a live-LLM evaluation. GRAO approvals are explicitly simulated by the labelled engineer fixture. Null violations means no executable plan, not zero violations. Latency includes extraction fixture evaluation and one plant solve divided by 18.',
        generated_at=utc_now_iso())


if __name__ == '__main__':
    print(json.dumps(run_benchmark(),indent=2))
