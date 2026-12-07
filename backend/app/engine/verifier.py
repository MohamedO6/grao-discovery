"""Runtime shield. Deliberately imports neither compiler nor solver."""
from app.schemas import *
from app.hashing import sha256_obj


def verify(snapshot, plan, constraints, check_binding=True, check_admission=True):
    violations, unverified, checks = [], [], 0

    def check(ok, cid, title, kind=ConstraintType.UNSUPPORTED, severity=Criticality.SAFETY, slot=None, message='Rule violated', asset_ids=None):
        nonlocal checks
        checks += 1
        if not ok:
            violations.append(Violation(constraint_id=cid, constraint_title=title,
                constraint_type=kind, severity=severity, slot=slot, message=message, asset_ids=asset_ids or []))

    check(plan.solver_status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE), 'solver_status', 'Feasible solver result')
    if violations:
        return VerificationReport(passed=False, checks_run=checks, violations=violations)
    T = snapshot.horizon_slots
    well_formed = set(plan.schedule) == {a.id for a in snapshot.assets} and all(len(v) == T and all(type(n) is int and n in (0, 1) for n in v) for v in plan.schedule.values())
    check(well_formed, 'schedule_shape', 'Complete binary schedule')
    if not well_formed:
        return VerificationReport(passed=False, checks_run=checks, violations=violations)
    if check_binding:
        check(plan.snapshot_hash == snapshot.snapshot_hash and snapshot.snapshot_hash == sha256_obj(snapshot.model_dump(mode='json', exclude={'snapshot_hash'})), 'snapshot_hash', 'Snapshot binding')
        check(plan.plan_hash == sha256_obj(plan.model_dump(mode='json', exclude={'plan_hash', 'solve_time_ms'})), 'plan_hash', 'Plan integrity')
    rows = plan.schedule
    caps = [snapshot.power_budget_kw + (snapshot.solar_profile_kw[t] if snapshot.solar_enabled else 0) for t in range(T)]
    approved = [c for c in constraints if c.approval_status == ApprovalStatus.APPROVED]
    if check_admission:
        check(snapshot.approved_constraint_ids == [c.id for c in approved] and
              sha256_obj([c.model_dump(mode='json') for c in approved]) == sha256_obj([c.model_dump(mode='json') for c in snapshot.approved_constraints]),
              'admission_binding', 'Admitted rule versions match the frozen snapshot')
    for c in approved:
        if c.constraint_type == ConstraintType.MAX_POWER_BUDGET:
            caps = [min(caps[t], c.params['max_kw'] + (snapshot.solar_profile_kw[t] if snapshot.solar_enabled else 0)) for t in range(T)]
    power = [sum(a.power_kw*rows[a.id][t] for a in snapshot.assets) for t in range(T)]
    for a in snapshot.assets:
        if a.role == AssetRole.PRODUCTION or a.required_slots:
            check(sum(rows[a.id]) == a.required_slots, f'target:{a.id}', f'{a.name} runtime', ConstraintType.REQUIRED_RUNTIME, Criticality.OPERATIONAL, asset_ids=[a.id])
        for t in a.fault_slots:
            check(not rows[a.id][t], f'fault:{a.id}', f'{a.name} physical fault', ConstraintType.MAINTENANCE_WINDOW, slot=t, asset_ids=[a.id])
    for t in range(T):
        check(power[t] <= caps[t]+1e-6, 'site_power', 'Physical power ceiling', ConstraintType.MAX_POWER_BUDGET, slot=t)
    check(len(plan.power_profile_kw) == T and all(abs(a-b) < 1e-6 for a,b in zip(power, plan.power_profile_kw)), 'reported_power', 'Recomputed power telemetry')
    check(len(plan.available_power_kw) == T and all(abs(a-b) < 1e-6 for a,b in zip(caps, plan.available_power_kw)), 'reported_capacity', 'Recomputed available capacity')
    for c in approved:
        k, p, a = c.constraint_type, c.params, c.asset_id
        ok = True
        try:
            if k == ConstraintType.UNSUPPORTED:
                unverified.append(c.id)
                ok = False
            elif k == ConstraintType.REQUIRED_RUNTIME:
                ok = sum(rows[a]) == p['required_slots']
            elif k == ConstraintType.MIN_CONTINUOUS_RUN:
                lengths, n = [], 0
                for v in rows[a]+[0]:
                    if v:
                        n += 1
                    elif n:
                        lengths.append(n)
                        n = 0
                ok = all(n >= p['min_slots'] for n in lengths)
            elif k == ConstraintType.PRECEDENCE:
                before = [t for t,v in enumerate(rows[p['before_asset_id']]) if v]
                after = [t for t,v in enumerate(rows[p['after_asset_id']]) if v]
                ok = not before or not after or max(before)+p.get('gap_slots',0) < min(after)
            elif k == ConstraintType.MAINTENANCE_WINDOW:
                ok = not any(rows[a][p['start_slot']:p['end_slot']])
            elif k == ConstraintType.CO_REQUIREMENT:
                for t,v in enumerate(rows[p['trigger_asset_id']]):
                    if v and (t+p.get('cooldown_slots',0) >= T or any(not rows[p['required_asset_id']][n] for n in range(t, min(T,t+p.get('cooldown_slots',0)+1)))):
                        ok = False
            elif k == ConstraintType.MUTUAL_EXCLUSION:
                ok = all(not (u and v) for u,v in zip(rows[p['asset_a_id']], rows[p['asset_b_id']]))
            elif k == ConstraintType.MAX_POWER_BUDGET:
                ok = all(power[t] <= p['max_kw']+(snapshot.solar_profile_kw[t] if snapshot.solar_enabled else 0)+1e-6 for t in range(T))
        except (KeyError, TypeError, IndexError):
            unverified.append(c.id)
            ok = False
        affected = list(dict.fromkeys([a]+[v for key,v in p.items() if key.endswith('_id') and isinstance(v,str)]))
        check(ok, c.id, c.title, k, c.criticality, message=f'{c.title}: schedule does not satisfy {k.value}', asset_ids=affected)
    return VerificationReport(passed=not violations and not unverified, checks_run=checks, violations=violations, unverified_constraints=unverified)


def verify_against_oracle(snapshot, plan):
    from app.scenario import oracle_constraints
    # Oracle power caps are the same physical snapshot; oracle rules are additional checks.
    return verify(snapshot, plan, oracle_constraints(), check_admission=False)
