# GRAO Discovery

An industrial scheduling demonstration where agents extract evidence, CP-SAT schedules production, and an independent Python runtime shield checks the result. The control center shows why a mathematically optimal baseline can still break plant operating rules.

## User guide and interface

Download the [complete Arabic user guide (20-page PDF)](frontend/public/grao-user-guide-ar.pdf). It covers the six views, first-run walkthrough, evidence review, scheduling, power and solar, faults and safe repairs, exports, benchmarking, setup and troubleshooting. The same guide is available from the sidebar and in-app quick start.

The v1.1 interface uses a purpose-built workshop identity: a custom GRAO mark, machine line drawings, a graphite navigation rail, clear action colors, larger type, searchable human-readable rules and contextual next steps. Views have direct links (`#overview`, `#documents`, `#review`, `#schedule`, `#certificate`, `#benchmarks`) and support browser history. Reset has a cancel path, reviews are traceable, and mobile navigation supports keyboard focus management.

See [the design rationale](docs/DESIGN_SYSTEM.md). The guide source is [tools/build-user-guide.py](tools/build-user-guide.py); install `tools/requirements-guide.txt` and run it to rebuild the PDF from the committed, real interface screenshots. These authoring dependencies are separate from the application runtime.

## Run locally on Windows

Requires Python 3.13 and Node.js 22 or later. From the repository root:

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
cd frontend
npm ci
cd ..
```

Start these in two terminals:

```powershell
cd backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open **http://127.0.0.1:3000**. API documentation: **http://127.0.0.1:8000/docs**. The first startup generates four source PDFs and a baseline run; demo state is saved in SQLite across restarts. `scripts/start-demo.ps1` starts both services in hidden helper processes and saves their PIDs for `scripts/stop-demo.ps1`.

## Five-minute demonstration

1. **Shift schedule:** the optimal fixed baseline has six oracle violations. It meets production and grid constraints but splits the extruder run and omits air/cooling dependencies.
2. **Run discovery:** watch Reader → Sceptic → Steward audit eleven candidate rules. Three traps are rejected and vague dusty-wind guidance is quarantined. Seven valid rules await engineer review.
3. **Rule review:** inspect source evidence, enter the demo reviewer label, and approve each pending rule. Each action freezes a new snapshot and replans. The final plan passes all seven plant rules and the independent oracle.
4. **Shift schedule:** inject a Machine B fault or a grid drop. At 65 kW, curing and its hard cooling requirements are infeasible. The diagnoser extracts an assumption core while retaining safety, lockout, fault, and grid boundaries. Apply the tested solar repair to recover a compliant schedule.
5. **Decision record:** inspect source quotes, reviewer timestamps, hashes, and 27 independent checks. Download JSON. **Benchmark lab:** run the eighteen labelled synthetic cases. **Reset demo** returns to the pre-discovery baseline.

## What is real, and what is simulated

- Scheduling, independent verification, PDF extraction, SHA-256 binding, SQLite persistence, SSE traces, human review, chaos injection, and repair feasibility checks execute real code.
- This is a local, single-engineer plant simulation. It does not connect to factory equipment. Reviewer names are audit labels, not authenticated identities; do not expose this service as a production control endpoint.
- Without configured providers, the UI explicitly reports **DETERMINISTIC REPLAY**. Replay parses a conservative obligation grammar from document text; it does not call a model or infer rules from arbitrary prose. The oracle lives separately in `scenario.py` and is never used by the Reader.
- Optional Gemini, Groq, and Ollama routes call the configured provider. Auto mode attempts configured Gemini/Groq and reachable Ollama, then visibly falls back to replay. Live provider calls were not exercised without user credentials. Provider quotas, availability, and billing depend on the user's account; the application does not guarantee free access.
- The benchmark measures **synthetic replay behavior**, not live-LLM accuracy. Its single-extractor configuration is an ungated deterministic proxy. Six clean cases and twelve traps are labelled independently of the admission code. A separate full-corpus solve is verified against the plant oracle. GRAO's benchmark engineer approvals are explicitly simulated. No executable plan is shown as `null` oracle violations, never as zero.
- Certificates attest only to the supplied snapshot and admitted constraints. Unknown physical requirements remain outside that guarantee. Baseline verification can pass while oracle compliance fails, and the UI displays both states.

## Design decisions that resolve blueprint ambiguities

- ECN-2026-03 supersedes **SOP Section 2 only**. SOP Section 3's batch handoff remains valid. Rejecting the entire SOP would discard the required precedence rule.
- CP-SAT returns a **sufficient** assumption core. The diagnoser reduces it by deletion; it does not claim a globally minimum-cardinality explanation. Safety constraints, faults, maintenance windows and power caps never receive removable assumptions.
- Division of an integer CP-SAT expression uses `add_division_equality`; Python `IntVar // 2` is not a valid modelling operation.
- Post-curing cooldown must fit inside the planning horizon. A final-slot curing start with unmet cooldown is forbidden.
- Snapshots deep-copy assets and the actual admitted rule versions, binding review evidence into the snapshot hash. Subsequent chaos or reviews cannot mutate historical runs.
- Only well-typed rules with passed quote/model/evidence gates may be approved. Unsupported rules fail closed in compilation and verification. Quarantine is not a bypass for rejected evidence.

## Checks

```powershell
backend/.venv/Scripts/python.exe -m pytest -c backend/pytest.ini backend/tests -q
backend/.venv/Scripts/python.exe backend/benchmarks/run_ablation.py
backend/.venv/Scripts/python.exe backend/export_types.py
cd frontend
npm run typecheck
npm run build
```

TypeScript contracts are generated from Pydantic JSON Schema; regenerate them after schema changes. `backend/requirements-lock.txt` and `frontend/package-lock.json` record the validated dependency versions. GitHub Actions runs backend tests, benchmark thresholds, contract drift, TypeScript, and the production build.

`examples/` contains exported baseline, verified, infeasible and repaired runs, a decision certificate, and the measured ablation output. Regenerate them with `backend/.venv/Scripts/python.exe backend/export_demo_evidence.py`; this uses a temporary database and explicitly simulated engineer reviews.

The browser audit covered desktop and mobile navigation, keyboard focus, baseline failure, discovery traces, all seven individual approvals, review-state persistence, a compliant schedule, 65 kW infeasibility, solar recovery, evidence highlighting, PDF upload, JSON download, and benchmark rendering. The six source-document pages and all twenty user-guide pages were rendered with Poppler and visually inspected.

## Structure

| Path | Responsibility |
| --- | --- |
| `backend/app/agents` | Provider router, Reader, Sceptic, Steward, LangGraph pipeline |
| `backend/app/engine` | Typed compiler, CP-SAT solver, independent shield, diagnoser, certificate |
| `backend/app/api` | REST endpoints, serialized mutations, SSE event stream |
| `backend/app/scenario.py` | Demo assets and separately authored engineer oracle |
| `backend/benchmarks` | 18 labelled fixtures and measured ablation runner |
| `backend/tests` | Math, safety, evidence traps, persistence and complete API demonstration |
| `data/corpus` | Four generated, synthetic engineering PDFs |
| `frontend/src/components` | Six industrial control-center views |

The included blueprint is a design reference. Changes and corrections are documented above rather than treating prose as executable instructions.
