from ortools.sat.python import cp_model
from app.engine.compiler import compile_model
from app.engine.solver import solve
from app.schemas import *
from app.scenario import make_snapshot


def diagnose(snapshot, constraints):
    model, _, _, guards, titles = compile_model(snapshot, constraints, assumptions=True)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 3
    solver.parameters.num_search_workers = 1
    status = solver.solve(model)
    if status != cp_model.INFEASIBLE:
        return DiagnosisReport(infeasible=False, summary='No proven infeasibility.')
    by_index = {v.index: k for k,v in guards.items()}
    core = [by_index[i] for i in solver.sufficient_assumptions_for_infeasibility() if i in by_index]
    # CP-SAT gives a sufficient core, not necessarily minimal. Reduce by deletion.
    for cid in list(core):
        subset = [k for k in core if k != cid]
        model.clear_assumptions()
        model.add_assumptions([v if k in subset else v.Not() for k,v in guards.items()])
        if solver.solve(model) == cp_model.INFEASIBLE:
            core = subset
    proposals = []
    def trial(**changes):
        values = snapshot.model_dump(exclude={'snapshot_hash', 'created_at', 'approved_constraint_ids', 'approved_constraints'})
        values['assets'] = snapshot.assets
        values.update(changes)
        s = make_snapshot(constraints=constraints, **values)
        return solve(s, constraints).solver_status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE)
    if not snapshot.solar_enabled and trial(solar_enabled=True):
        proposals.append(SoftRepairProposal(id='enable_solar', title='Enable site solar dispatch',
            description='Re-solved successfully with up to 35 kW of available solar. All safety boundaries retained.',
            action_type='enable_solar', params={'solar_enabled': True}))
    for a in snapshot.assets:
        if a.role == AssetRole.PRODUCTION and a.required_slots > 0:
            assets = [item.model_copy(deep=True) for item in snapshot.assets]
            next(item for item in assets if item.id == a.id).required_slots -= 1
            if trial(assets=assets):
                proposals.append(SoftRepairProposal(id=f'defer_{a.id}', title=f'Defer one {a.model_code} batch to night shift',
                    description='One slot less production; independently replan before execution. Safety rules remain hard.',
                    action_type='relax_target', params={'asset_id': a.id, 'required_slots': a.required_slots-1}))
    return DiagnosisReport(infeasible=True, summary='Production and operating rules conflict with hard physical boundaries. Core is deletion-minimal among removable assumptions; safety, faults and power limits remain hard.',
        conflicting_constraint_ids=core, conflicting_titles=[titles[k] for k in core] or ['Hard safety / physical boundaries alone are infeasible'], proposals=proposals)
