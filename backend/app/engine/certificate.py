from app.schemas import *
from app.hashing import sha256_obj


def certificate(run_id, snapshot, plan, constraints, report, diagnosis=None):
    admitted = [dict(id=c.id, title=c.title, type=c.constraint_type.value, params=c.params,
        source_doc_title=c.source_doc_title, source_doc_id=c.source_doc_id, page_number=c.page_number,
        exact_quote=c.exact_quote, approval_status=c.approval_status.value,
        reviewed_by=c.reviewed_by, reviewed_at=c.reviewed_at) for c in constraints if c.approval_status == ApprovalStatus.APPROVED]
    rejected = [dict(id=c.id, title=c.title, sceptic_verdict=c.sceptic.verdict.value,
        sceptic_notes=c.sceptic.sceptic_notes, approval_status=c.approval_status.value)
        for c in constraints if c.approval_status in (ApprovalStatus.REJECTED, ApprovalStatus.QUARANTINED)]
    pending = [c for c in constraints if c.approval_status == ApprovalStatus.PENDING]
    flags = [f'{len(pending)} discovered rules await engineer review'] if pending else []
    if not constraints:
        flags.append('Baseline only: undiscovered operational rules are outside admitted checks')
    return DecisionCertificate(certificate_id='cert_'+sha256_obj({'run':run_id,'snapshot':snapshot.snapshot_hash,'plan':plan.plan_hash})[:20],
        run_id=run_id, snapshot_hash=snapshot.snapshot_hash, plan_hash=plan.plan_hash,
        solver_status=plan.solver_status, admitted_constraints=admitted, rejected_or_quarantined=rejected,
        verification_report=report, diagnosis=diagnosis, uncertainty_flags=flags,
        engineer_approval_status='AWAITING_APPROVAL' if pending or not constraints else 'REVIEWED_CONSTRAINTS_ONLY')
