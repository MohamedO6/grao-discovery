import ast
from pathlib import Path
import pytest
from app.scenario import make_snapshot, oracle_constraints
from app.engine.solver import solve, plan_digest
from app.engine.verifier import verify, verify_against_oracle
from app.schemas import *


def test_baseline_is_optimal_but_physically_wrong():
    s = make_snapshot()
    plan = solve(s, [])
    assert plan.solver_status == SolverStatus.OPTIMAL
    assert verify(s, plan, []).passed
    report = verify_against_oracle(s, plan)
    assert not report.passed and len(report.violations) >= 3


def test_oracle_plan_is_independently_verified():
    rules = oracle_constraints()
    s = make_snapshot(constraints=rules)
    plan = solve(s, rules)
    assert plan.solver_status == SolverStatus.OPTIMAL
    assert verify(s, plan, rules).passed
    assert verify_against_oracle(s, plan).passed


def test_schedule_tampering_and_telemetry_tampering_fail():
    rules = oracle_constraints()
    s = make_snapshot(constraints=rules)
    plan = solve(s, rules)
    plan.power_profile_kw[0] += 1
    assert not verify(s, plan, rules).passed
    plan = solve(s, rules)
    plan.schedule['machine_a'][0] = 2
    assert not verify(s, plan, rules).passed


def test_unknown_approved_rule_fails_closed():
    s = make_snapshot()
    plan = solve(s, [])
    rule = oracle_constraints()[0].model_copy(update={'constraint_type': ConstraintType.UNSUPPORTED})
    report = verify(s, plan, [rule])
    assert not report.passed and rule.id in report.unverified_constraints
    with pytest.raises(ValueError, match='Unsupported'):
        solve(s, [rule])


def test_verifier_has_no_engine_dependency():
    tree = ast.parse((Path(__file__).parents[1]/'app/engine/verifier.py').read_text())
    imports = [n.module or '' for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    assert not any('compiler' in n or 'solver' in n for n in imports)


@pytest.mark.parametrize('kind,params', [
    (ConstraintType.MUTUAL_EXCLUSION, {'asset_a_id':'machine_a','asset_b_id':'machine_c'}),
    (ConstraintType.MAX_POWER_BUDGET, {'max_kw':95}),
    (ConstraintType.REQUIRED_RUNTIME, {'required_slots':3}),
])
def test_additional_constraint_types(kind, params):
    rule = oracle_constraints()[0].model_copy(update={'constraint_type':kind, 'params':params})
    s = make_snapshot(constraints=[rule])
    p = solve(s, [rule])
    assert verify(s, p, [rule]).passed


def test_fault_slots_remain_hard():
    rules = oracle_constraints()
    s = make_snapshot(constraints=rules)
    s.assets[1].fault_slots = [3,4]
    s = make_snapshot(assets=s.assets, constraints=rules)
    p = solve(s, rules)
    assert verify(s, p, rules).passed
    assert not any(p.schedule['machine_b'][3:5])


def test_cooldown_must_finish_within_horizon():
    rules = oracle_constraints()
    s = make_snapshot(constraints=rules)
    s.assets[2].fault_slots = list(range(9))
    s.assets[2].required_slots = 1
    s = make_snapshot(assets=s.assets, constraints=rules)
    assert solve(s, rules).solver_status == SolverStatus.INFEASIBLE


def test_snapshot_versions_and_assets_are_frozen():
    assets, rules = make_snapshot().assets, oracle_constraints()
    snapshot = make_snapshot(assets=assets,constraints=rules)
    original_hash=snapshot.snapshot_hash
    assets[0].fault_slots.append(0)
    rules[0].params['min_slots']=9
    assert snapshot.assets[0].fault_slots==[]
    assert snapshot.approved_constraints[0].params['min_slots']==3
    assert snapshot.snapshot_hash==original_hash


def test_external_constraint_versions_cannot_change_attested_rules():
    rules=oracle_constraints()
    snapshot=make_snapshot(constraints=rules)
    plan=solve(snapshot,rules)
    rules[0].params['min_slots']=1
    report=verify(snapshot,plan,rules)
    assert not report.passed
    assert any(v.constraint_id=='admission_binding' for v in report.violations)
