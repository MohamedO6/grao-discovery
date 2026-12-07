import math
from app.schemas import *
from app.hashing import sha256_obj
from app.engine.validation import validate_params


def normalize_rule(candidate, assessment, documents, assets, horizon=10, start_hour=8):
    p = dict(candidate.params)
    status = ApprovalStatus.PENDING
    notes = 'Typed parameters validated. Engineer review required before compilation.'
    try:
        if 'duration_value' in p:
            value, unit = p.pop('duration_value'), p.pop('duration_unit')
            slots = float(value)/(60 if unit.startswith('minute') else 1)
            if not slots.is_integer():
                raise ValueError('Duration is not representable by whole hourly slots')
            p['min_slots'] = int(slots)
        if 'start_hour' in p:
            p['start_slot'] = p.pop('start_hour')-start_hour
            p['end_slot'] = p.pop('end_hour')-start_hour
        if 'cooldown_value' in p:
            value, unit = p.pop('cooldown_value'), p.pop('cooldown_unit')
            slots = float(value)/(60 if unit.startswith('minute') else 1)
            if not slots.is_integer():
                raise ValueError('Cooldown is not representable by whole hourly slots')
            p['cooldown_slots'] = int(slots)
        typed = candidate.model_copy(update={'params':p})
        validate_params(typed, assets, horizon)
    except (ValueError, TypeError, KeyError) as exc:
        status, notes = ApprovalStatus.QUARANTINED, 'AMBIGUOUS QUARANTINED: '+str(exc)
    if assessment.verdict == ScepticVerdict.REJECT:
        status = ApprovalStatus.REJECTED
        notes = 'REJECTED BY EVIDENCE AUDIT: '+assessment.sceptic_notes
    elif assessment.verdict == ScepticVerdict.CHALLENGE or candidate.constraint_type == ConstraintType.UNSUPPORTED:
        status = ApprovalStatus.QUARANTINED
    if status == ApprovalStatus.PENDING and candidate.criticality == Criticality.SAFETY:
        notes = 'SAFETY CRITICAL: mandatory explicit engineer approval. '+notes
    source = next((d for d in documents if d.id == candidate.source_doc_id), None)
    identity = {'doc':candidate.source_doc_id,'sha256':source.sha256 if source else '', 'page':candidate.page_number,'quote':candidate.exact_quote,'type':candidate.constraint_type,'params':p}
    return Constraint(**candidate.model_dump(exclude={'params','unit_normalized'}), params=p, id='rule_'+sha256_obj(identity)[:16],
        source_doc_title=source.title if source else 'Unknown source', sceptic=assessment,
        approval_status=status, unit_normalized='hourly slots', steward_notes=notes)
