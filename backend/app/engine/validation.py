"""Typed admission checks, independent of solver implementation."""
from app.schemas import ConstraintType as K


def validate_params(rule, assets, horizon):
    p, k = rule.params, rule.constraint_type
    ids = {a.id for a in assets}
    required = {
        K.REQUIRED_RUNTIME: {'required_slots'}, K.MIN_CONTINUOUS_RUN: {'min_slots'},
        K.PRECEDENCE: {'before_asset_id', 'after_asset_id'},
        K.MAINTENANCE_WINDOW: {'start_slot', 'end_slot'},
        K.CO_REQUIREMENT: {'trigger_asset_id', 'required_asset_id'},
        K.MAX_POWER_BUDGET: {'max_kw'}, K.MUTUAL_EXCLUSION: {'asset_a_id', 'asset_b_id'},
    }
    if k == K.UNSUPPORTED:
        raise ValueError('Unsupported rule cannot be compiled')
    if rule.asset_id not in ids or not required[k].issubset(p):
        raise ValueError('Unknown asset or missing typed parameters')
    allowed = required[k] | ({'gap_slots'} if k == K.PRECEDENCE else {'cooldown_slots'} if k == K.CO_REQUIREMENT else set())
    if set(p) - allowed:
        raise ValueError('Unexpected parameters require engineer clarification')
    for key, value in p.items():
        if key.endswith('_id') and value not in ids:
            raise ValueError(f'Unknown asset: {value}')
        if key.endswith('_slots') or key in ('start_slot', 'end_slot'):
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= horizon:
                raise ValueError(f'Invalid integer slot parameter: {key}')
    if k == K.MIN_CONTINUOUS_RUN and p['min_slots'] < 1:
        raise ValueError('Minimum run must be positive')
    if k == K.MAINTENANCE_WINDOW and p['end_slot'] <= p['start_slot']:
        raise ValueError('Maintenance window must have positive length')
    if k == K.MAX_POWER_BUDGET:
        import math
        if isinstance(p['max_kw'], bool) or not isinstance(p['max_kw'], (int, float)) or not math.isfinite(p['max_kw']) or p['max_kw'] < 0:
            raise ValueError('Invalid power cap')


def validate_snapshot(s):
    import math
    if not 1 <= s.horizon_slots <= 48 or len({a.id for a in s.assets}) != len(s.assets):
        raise ValueError('Invalid horizon or duplicate assets')
    if len(s.tariff_per_kwh) != s.horizon_slots or len(s.solar_profile_kw) != s.horizon_slots:
        raise ValueError('Profiles must cover the entire horizon')
    values = [s.power_budget_kw, *s.tariff_per_kwh, *s.solar_profile_kw, *[a.power_kw for a in s.assets]]
    if any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError('Power and tariff must be finite and nonnegative')
    for a in s.assets:
        if not 0 <= a.required_slots <= s.horizon_slots or any(t < 0 or t >= s.horizon_slots for t in a.fault_slots):
            raise ValueError('Invalid production target or fault slot')
