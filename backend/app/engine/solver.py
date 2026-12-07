from time import perf_counter
from ortools.sat.python import cp_model
from app.config import settings
from app.hashing import sha256_obj
from app.schemas import Plan, ObjectiveBreakdown, SolverStatus
from app.engine.compiler import compile_model


def plan_digest(plan):
    return sha256_obj(plan.model_dump(mode='json', exclude={'plan_hash', 'solve_time_ms'}))


def solve(snapshot, constraints):
    began = perf_counter()
    model, x, available, _, _ = compile_model(snapshot, constraints)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = settings.solver_timeout_seconds
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 0
    status = SolverStatus(solver.status_name(solver.solve(model)))
    schedule, power, objective = {}, [], ObjectiveBreakdown()
    if status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE):
        schedule = {a.id: [solver.value(x[a.id, t]) for t in range(snapshot.horizon_slots)] for a in snapshot.assets}
        power = [sum(a.power_kw*schedule[a.id][t] for a in snapshot.assets) for t in range(snapshot.horizon_slots)]
        objective = ObjectiveBreakdown(energy_cost_egp=round(sum(p*r for p, r in zip(power, snapshot.tariff_per_kwh)), 4),
            peak_demand_kw=max(power, default=0), total_energy_kwh=sum(power),
            switching_count=sum(v and (t == 0 or not row[t-1]) for row in schedule.values() for t, v in enumerate(row)),
            total_objective_score=solver.objective_value)
    plan = Plan(plan_hash='', snapshot_hash=snapshot.snapshot_hash, solver_status=status,
                solve_time_ms=(perf_counter()-began)*1000, schedule=schedule,
                power_profile_kw=power, available_power_kw=available, objective=objective)
    plan.plan_hash = plan_digest(plan)
    return plan
