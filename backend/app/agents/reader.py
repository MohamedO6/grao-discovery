"""Conservative text grammar for the visibly labelled offline replay mode."""
import re
from app.schemas import CandidateRule, ConstraintType as K, Criticality
from app.pdf_parser import normalize


def replay_extract(documents, assets):
    models = {a.model_code: a.id for a in assets}
    models['CP-X100'] = 'compressor'  # Legacy variant identity, NOT applicability.
    result = []
    for doc in documents:
        for page in doc.pages:
            for paragraph in page.text.split('\n\n'):
                q = normalize(paragraph)
                low = q.lower()
                found = [(m, models[m]) for m in re.findall(r'\b(?:EX-\d+|PK-\d+|TC-\d+|CP-X\d+|CH-\d+|WP-\d+)\b', q) if m in models]
                # PDF layout headings and running furniture are not evidence rules.
                if not re.search(r'\b(must|may|locked out|avoid|try to schedule|shall)\b', low):
                    continue
                a = found[0][1] if found else assets[0].id
                model = found[0][0] if found else None
                k, p, unit, confidence, criticality = K.UNSUPPORTED, {}, '', .55, Criticality.OPERATIONAL
                if 'warm-start increments' in low or 'continuously for at least' in low or ('continuous' in low and len(found) == 1):
                    duration = re.search(r'(\d+)\s*[- ]?\s*(minutes?|hours?)', low)
                    if duration:
                        k = K.MIN_CONTINUOUS_RUN
                        p = {'duration_value': int(duration[1]), 'duration_unit': duration[2]}
                        unit, confidence = duration[0], .96
                elif ('must not start until' in low or 'shall start after' in low) and len(found) >= 2:
                    k, p, confidence = K.PRECEDENCE, {'before_asset_id':found[1][1], 'after_asset_id':a, 'gap_slots':0}, .97
                elif 'locked out' in low:
                    times = re.findall(r'(\d{1,2}):00', q)
                    if len(times) >= 2:
                        k, p, unit, confidence = K.MAINTENANCE_WINDOW, {'start_hour':int(times[0]),'end_hour':int(times[1])}, 'clock hours', .99
                        criticality = Criticality.SAFETY
                elif ('whenever' in low or 'during all active hours' in low) and len(found) >= 2:
                    k, p, confidence = K.CO_REQUIREMENT, {'trigger_asset_id':found[1][1], 'required_asset_id':a, 'cooldown_slots':0}, .98
                    if 'cooldown' in low:
                        duration = re.search(r'plus\s+(\d+)\s*(hours?|minutes?)', low)
                        if duration:
                            p.update(cooldown_value=int(duration[1]), cooldown_unit=duration[2])
                        criticality = Criticality.SAFETY
                    if 'cooling loop' in low:
                        criticality = Criticality.SAFETY
                elif 'mutually exclusive' in low and len(found) >= 2:
                    k, p, confidence = K.MUTUAL_EXCLUSION, {'asset_a_id':a, 'asset_b_id':found[1][1]}, .95
                result.append(CandidateRule(title=q[:90], asset_id=a, constraint_type=k, params=p,
                    unit_raw=unit, source_doc_id=doc.id, page_number=page.page_number, exact_quote=q,
                    applies_to_model=model, criticality=criticality, confidence=confidence,
                    reader_reasoning='Deterministic replay: extracted explicit obligation from page text; no inferred schedule windows.'))
    return result
