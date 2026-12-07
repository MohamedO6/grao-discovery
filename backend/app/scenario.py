"""Engineer-authored demo plant and oracle. Never used by the Reader."""
from app.schemas import *
from app.hashing import sha256_obj


def seed_assets():
    rows = [
        ('machine_a', 'Extruder / Mixer A', 'EX-200', 40, 'production', 3),
        ('machine_b', 'Packaging Line B', 'PK-450', 30, 'production', 2),
        ('machine_c', 'Thermal Curing C', 'TC-900', 50, 'production', 2),
        ('compressor', 'Air Compressor', 'CP-X200', 20, 'auxiliary', 0),
        ('chiller', 'Industrial Chiller', 'CH-500', 25, 'auxiliary', 0),
        ('pump', 'Cooling Water Pump', 'WP-120', 15, 'auxiliary', 0),
    ]
    return [Asset(id=i, name=n, model_code=m, power_kw=p, role=r, required_slots=h)
            for i, n, m, p, r, h in rows]


def oracle_constraints():
    rows = [
        ('continuous_a', 'Extruder minimum continuous run', 'machine_a', 'min_continuous_run', {'min_slots': 3}, 'operational'),
        ('sequence_ab', 'Packaging after extrusion', 'machine_b', 'precedence', {'before_asset_id': 'machine_a', 'after_asset_id': 'machine_b', 'gap_slots': 0}, 'operational'),
        ('air_a', 'Air supply for Extruder A', 'machine_a', 'co_requirement', {'trigger_asset_id': 'machine_a', 'required_asset_id': 'compressor', 'cooldown_slots': 0}, 'operational'),
        ('air_b', 'Air supply for Packaging B', 'machine_b', 'co_requirement', {'trigger_asset_id': 'machine_b', 'required_asset_id': 'compressor', 'cooldown_slots': 0}, 'operational'),
        ('water_c', 'Curing water loop', 'machine_c', 'co_requirement', {'trigger_asset_id': 'machine_c', 'required_asset_id': 'pump', 'cooldown_slots': 0}, 'safety'),
        ('cool_c', 'Curing cooling and cooldown', 'machine_c', 'co_requirement', {'trigger_asset_id': 'machine_c', 'required_asset_id': 'chiller', 'cooldown_slots': 1}, 'safety'),
        ('lockout_c', 'MWO-408 bearing calibration lockout', 'machine_c', 'maintenance_window', {'start_slot': 3, 'end_slot': 5}, 'safety'),
    ]
    return [Constraint(id=i, title=t, asset_id=a, constraint_type=k, params=p,
                       source_doc_id='engineer_oracle', source_doc_title='Engineer ground truth',
                       page_number=1, exact_quote=t, criticality=c, origin='manual',
                       approval_status='approved', sceptic=ScepticAssessment(verdict='pass', quote_verified_in_source=True))
            for i, t, a, k, p, c in rows]


def make_snapshot(assets=None, constraints=None, **kwargs):
    approved = [c.model_copy(deep=True) for c in (constraints or []) if c.approval_status == ApprovalStatus.APPROVED]
    kwargs.setdefault('solar_profile_kw', [0, 5, 15, 25, 35, 35, 25, 15, 5, 0])
    snap = Snapshot(snapshot_hash='', assets=[a.model_copy(deep=True) for a in (assets if assets is not None else seed_assets())],
                    approved_constraint_ids=[c.id for c in approved], approved_constraints=approved,
                    **kwargs)
    snap.snapshot_hash = sha256_obj(snap.model_dump(mode='json', exclude={'snapshot_hash'}))
    return snap
