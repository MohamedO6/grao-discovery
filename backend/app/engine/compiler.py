from ortools.sat.python import cp_model
from app.schemas import ApprovalStatus, ConstraintType as K, Criticality, AssetRole
from app.engine.validation import validate_params, validate_snapshot


def compile_model(snapshot, constraints, assumptions=False):
    validate_snapshot(snapshot)
    model = cp_model.CpModel()
    T = snapshot.horizon_slots
    x = {(a.id, t): model.new_bool_var(f'x_{a.id}_{t}') for a in snapshot.assets for t in range(T)}
    start = {(a.id, t): model.new_bool_var(f'start_{a.id}_{t}') for a in snapshot.assets for t in range(T)}
    guards, titles = {}, {}

    def guard(cid, title, hard=False):
        if not assumptions or hard:
            return None
        literal = model.new_bool_var(f'assume_{cid}')
        model.add_assumption(literal)
        guards[cid], titles[cid] = literal, title
        return literal

    def add(expr, literal=None):
        c = model.add(expr)
        if literal is not None:
            c.only_enforce_if(literal)

    for a in snapshot.assets:
        for t in range(T):
            if t == 0:
                add(start[a.id, t] == x[a.id, t])
            else:
                add(start[a.id, t] >= x[a.id, t] - x[a.id, t-1])
                add(start[a.id, t] <= x[a.id, t])
                add(start[a.id, t] <= 1 - x[a.id, t-1])
        if a.role == AssetRole.PRODUCTION or a.required_slots > 0:
            g = guard(f'target:{a.id}', f'{a.name}: {a.required_slots} production slots')
            add(sum(x[a.id, t] for t in range(T)) == a.required_slots, g)
        for t in a.fault_slots:
            add(x[a.id, t] == 0)
    available = [snapshot.power_budget_kw + (snapshot.solar_profile_kw[t] if snapshot.solar_enabled else 0) for t in range(T)]
    admitted = [c for c in constraints if c.approval_status == ApprovalStatus.APPROVED]
    for c in admitted:
        validate_params(c, snapshot.assets, T)
        p, k, a = c.params, c.constraint_type, c.asset_id
        hard = c.criticality == Criticality.SAFETY or k in (K.MAINTENANCE_WINDOW, K.MAX_POWER_BUDGET)
        g = guard(c.id, c.title, hard)
        if k == K.REQUIRED_RUNTIME:
            add(sum(x[a, t] for t in range(T)) == p['required_slots'], g)
        elif k == K.MIN_CONTINUOUS_RUN:
            L = p['min_slots']
            for t in range(T):
                if t > T-L:
                    add(start[a, t] == 0, g)
                else:
                    for n in range(t, t+L):
                        add(x[a, n] >= start[a, t], g)
        elif k == K.PRECEDENCE:
            for b in range(T):
                for after in range(min(T, b+p.get('gap_slots', 0)+1)):
                    add(x[p['before_asset_id'], b] + x[p['after_asset_id'], after] <= 1, g)
        elif k == K.MAINTENANCE_WINDOW:
            for t in range(p['start_slot'], p['end_slot']):
                add(x[a, t] == 0, g)
        elif k == K.CO_REQUIREMENT:
            cooldown = p.get('cooldown_slots', 0)
            for t in range(T):
                trigger = x[p['trigger_asset_id'], t]
                if t+cooldown >= T:
                    add(trigger == 0, g)
                for n in range(t, min(T, t+cooldown+1)):
                    add(x[p['required_asset_id'], n] >= trigger, g)
        elif k == K.MUTUAL_EXCLUSION:
            for t in range(T):
                add(x[p['asset_a_id'], t] + x[p['asset_b_id'], t] <= 1, g)
        elif k == K.MAX_POWER_BUDGET:
            available = [min(available[t], p['max_kw'] + (snapshot.solar_profile_kw[t] if snapshot.solar_enabled else 0)) for t in range(T)]
    loads = [sum(round(a.power_kw*100)*x[a.id, t] for a in snapshot.assets) for t in range(T)]
    for t in range(T):
        add(loads[t] <= round(available[t]*100))
    peak = model.new_int_var(0, round(sum(a.power_kw for a in snapshot.assets)*100), 'peak_kw_scaled')
    for load in loads:
        add(peak >= load)
    half_peak = model.new_int_var(0, round(sum(a.power_kw for a in snapshot.assets)*100), 'half_peak')
    model.add_division_equality(half_peak, peak, 2)
    energy = sum(round(a.power_kw*snapshot.tariff_per_kwh[t]*100)*x[a.id, t] for a in snapshot.assets for t in range(T))
    model.minimize(energy + half_peak + sum(start.values())*50 + sum(t*x[a.id, t] for a in snapshot.assets for t in range(T)))
    return model, x, available, guards, titles
