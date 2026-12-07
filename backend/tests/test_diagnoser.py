from app.scenario import make_snapshot, oracle_constraints
from app.engine.solver import solve
from app.engine.diagnoser import diagnose
from app.engine.verifier import verify
from app.schemas import SolverStatus


def test_power_drop_is_infeasible_and_never_relaxes_safety():
    rules = oracle_constraints()
    s = make_snapshot(constraints=rules, power_budget_kw=65)
    assert solve(s, rules).solver_status == SolverStatus.INFEASIBLE
    d = diagnose(s, rules)
    assert d.infeasible and d.conflicting_constraint_ids
    assert not {'lockout_c', 'cool_c', 'water_c'}.intersection(d.conflicting_constraint_ids)
    assert all(p.preserves_safety_limits for p in d.proposals)
    assert all(p.action_type in ('enable_solar','relax_target') for p in d.proposals)
    for proposal in d.proposals:
        assets = [a.model_copy(deep=True) for a in s.assets]
        solar = s.solar_enabled
        if proposal.action_type == 'enable_solar':
            solar = True
        else:
            next(a for a in assets if a.id == proposal.params['asset_id']).required_slots = proposal.params['required_slots']
        repaired = make_snapshot(assets=assets, constraints=rules, power_budget_kw=65, solar_enabled=solar)
        plan = solve(repaired, rules)
        assert verify(repaired, plan, rules).passed


def test_feasible_plan_has_no_diagnosis():
    rules = oracle_constraints()
    assert not diagnose(make_snapshot(constraints=rules), rules).infeasible
