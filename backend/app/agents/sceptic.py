import re
from app.schemas import *
from app.pdf_parser import normalize


def assess(candidate, documents, assets):
    by_id = {d.id:d for d in documents}
    doc = by_id.get(candidate.source_doc_id)
    page = next((p for p in doc.pages if p.page_number == candidate.page_number), None) if doc else None
    quote_ok = bool(page and candidate.exact_quote.strip() and normalize(candidate.exact_quote) in normalize(page.text))
    asset = next((a for a in assets if a.id == candidate.asset_id), None)
    model_match = bool(asset and (not candidate.applies_to_model or asset.model_code == candidate.applies_to_model))
    result = ScepticAssessment(verdict='pass', quote_verified_in_source=quote_ok, model_match=model_match)
    notes = []
    if not quote_ok:
        result.verdict = ScepticVerdict.REJECT
        notes.append('QUOTE AUDIT FAILED: exact evidence does not exist on the cited page.')
    if not model_match:
        result.verdict = ScepticVerdict.REJECT
        notes.append('MODEL MISMATCH CAUGHT: rule applies to a different equipment variant.')
    if doc:
        for newer in documents:
            if newer.supersedes_doc_id == doc.id and newer.effective_date > doc.effective_date:
                text = normalize(' '.join(p.text for p in newer.pages)).lower()
                # ECN supersedes Section 2, not SOP Section 3's handoff rule.
                section_limited = 'section 2' in text
                if not section_limited or candidate.constraint_type == ConstraintType.MIN_CONTINUOUS_RUN:
                    result.version_superseded = True
                    result.verdict = ScepticVerdict.REJECT
                    result.counter_evidence_doc_id = newer.id
                    result.counter_evidence_quote = next((normalize(p.text) for p in newer.pages if 'supersedes' in p.text.lower()), '')
                    notes.append('SUPERSEDED BY '+newer.title+': obsolete operating procedure.')
    # Explicit scheduling requests cannot override authoritative lockouts, even in the same PDF.
    low = normalize(candidate.exact_quote).lower()
    if 'schedule' in low and candidate.asset_id:
        hours = [int(h) for h in re.findall(r'(\d{1,2}):00', low)]
        for other in documents:
            for p in other.pages:
                for block in p.text.split('\n\n'):
                    if 'locked out' not in block.lower() or (asset and asset.model_code not in block):
                        continue
                    lock = [int(h) for h in re.findall(r'(\d{1,2}):00', block)]
                    if len(hours)>=2 and len(lock)>=2 and max(hours[0],lock[0]) < min(hours[1],lock[1]):
                        result.contradiction_found = True
                        result.verdict = ScepticVerdict.REJECT
                        result.counter_evidence_doc_id, result.counter_evidence_quote = other.id, normalize(block)
                        notes.append(f'CONTRADICTION REJECTED: authoritative lockout in {other.title}, page {p.page_number}.')
    if result.verdict == ScepticVerdict.PASS and candidate.confidence < .85:
        result.verdict = ScepticVerdict.CHALLENGE
        notes.append('Ambiguous or low-confidence semantics require engineer clarification.')
    result.sceptic_notes = ' '.join(notes) or 'Source quote and equipment identity verified; no known evidence conflict.'
    return result
