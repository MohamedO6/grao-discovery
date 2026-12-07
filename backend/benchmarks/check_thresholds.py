from run_ablation import run_benchmark
import json

result = run_benchmark()
grao = next(r for r in result['rows'] if r['mode']=='grao')
single = next(r for r in result['rows'] if r['mode']=='single')
assert result['fixture_count'] == 18
assert grao['precision'] >= .8 and grao['recall'] >= .85
assert grao['unapproved_critical_admissions'] == 0
assert grao['oracle_hard_constraint_violations'] == 0
assert grao['precision'] > single['precision']
assert grao['trap_rejection_rate'] > single['trap_rejection_rate']
assert grao['executable_first_time_rate'] == 100
print(json.dumps(result,indent=2))
