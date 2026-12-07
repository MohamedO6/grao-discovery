"""Export real API demo runs into reviewable JSON, using a temporary database."""
import json
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from app.config import settings
from app.db import store
from app.main import app
from benchmarks.run_ablation import run_benchmark


def export():
    destination = Path(__file__).resolve().parents[1]/'examples'
    destination.mkdir(exist_ok=True)
    settings.grao_llm_mode = 'replay'
    with tempfile.TemporaryDirectory() as temporary:
        store.path = Path(temporary)/'evidence.db'
        with TestClient(app) as client:
            def save(name, value):
                (destination/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
            def post(path, payload=None):
                response = client.post(path,json=payload or {})
                response.raise_for_status()
                return response.json()
            save('baseline-run.json',client.get('/api/state').json()['baseline_run'])
            post('/api/discover')
            for rule in client.get('/api/constraints').json():
                if rule['approval_status']=='pending':
                    post(f'/api/constraints/{rule["id"]}/review',{'action':'approve','reviewer':'Demo Engineer (simulated review)'})
            verified = post('/api/runs')
            assert verified['verification_against_approved']['passed']
            assert verified['verification_against_oracle']['passed']
            save('verified-run.json',verified)
            faulted = post('/api/events/inject',{'event_type':'power_drop','new_power_budget_kw':65})
            assert faulted['plan']['solver_status']=='INFEASIBLE'
            save('infeasible-run.json',faulted)
            repaired = post('/api/events/inject',{'event_type':'apply_soft_repair','soft_repair_id':faulted['diagnosis']['proposals'][0]['id']})
            assert repaired['verification_against_approved']['passed']
            assert repaired['verification_against_oracle']['passed']
            save('repaired-run.json',repaired)
            save('decision-certificate.json',repaired['certificate'])
            save('ablation-results.json',run_benchmark())
    print(f'Exported six measured demo artifacts to {destination}')


if __name__=='__main__':
    export()
