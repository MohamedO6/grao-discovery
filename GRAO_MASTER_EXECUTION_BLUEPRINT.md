# GRAO-Discovery — Master Agent & Engineer Execution Blueprint

> **Purpose of this document:** This is a complete, literal, zero-ambiguity engineering specification for building **GRAO-Discovery (Autonomous Industrial Intelligence)**. Any AI coding agent or human team member reading this document must be able to build, test, and demo the exact winning system without guessing architecture, data models, math equations, UI aesthetics, or demo choreography.

---

## 0. Current Workspace State (Do Not Recreate Blindly)

The repository root (`c:\Users\moham\Desktop\AI Hackathon`) already contains the initial foundation:
- `.gitignore`
- `backend/requirements.txt`
- `backend/.env.example` (Free-tier config: Gemini AI Studio Free, Groq Free, Ollama Local, Deterministic Replay)
- `backend/.venv/` (Python 3.13 virtual environment with `fastapi`, `ortools`, `pymupdf`, `reportlab`, `langgraph`, `google-genai`, `pytest`, `sse-starlette` installed)
- `backend/app/config.py` (`Settings`, `DATA_DIR`, `CORPUS_DIR`, `UPLOADS_DIR`, `DB_PATH`)
- `backend/app/hashing.py` (`canonical_json`, `sha256_text`, `sha256_bytes`, `sha256_obj`)
- `backend/app/schemas.py` (Complete Pydantic v2 contracts for `Asset`, `Document`, `CandidateRule`, `ScepticAssessment`, `Constraint`, `Snapshot`, `Plan`, `VerificationReport`, `DiagnosisReport`, `DecisionCertificate`, `RunLog`, `AgentTraceEvent`, `ChaosEventRequest`, `ReviewActionRequest`)

**Rule for executing agents:** Read `backend/app/schemas.py` and `backend/app/config.py` first and preserve exact field names and enum values across backend, solver, agents, and frontend.

---

## 1. The Winning Thesis & Non-Negotiable Architecture

### Why GRAO-Discovery Wins
Most AI hackathon projects fail because they are either **RAG chatbots over PDFs** (unverified text, hallucination risk) or **multi-agent chat loops** (no mathematical guarantee). **GRAO-Discovery** implements a **Neuro-Symbolic Industrial Decision Platform**:
1. **Agents discover; Math solves; Independent Code verifies.**
2. **LLMs never invent solver math or relax safety limits.** They extract candidate rules with verbatim quotes and page numbers (`Reader`), adversarially hunt traps/contradictions/wrong machine models (`Sceptic`), and deterministically type/normalize rules for Human-in-the-Loop (HIL) approval (`Steward`).
3. **Deterministic Mathematical Core (`OR-Tools CP-SAT`)** compiles *only* engineer-approved typed constraints into an exact discrete schedule.
4. **Independent Runtime Shield (`verifier.py`)** checks every solved plan using completely decoupled Python logic (never sharing code with `compiler.py`) and emits a SHA-256 hash-bound **Decision Certificate**—or an honest **Infeasibility Diagnosis** with safe soft-repair options.
5. **100% Free-Cost Operation:** Uses Google Gemini Free Tier (`gemini-2.5-flash`), optional Groq Free Tier (`llama-3.3-70b-versatile`) or local Ollama, and a built-in **Deterministic Hybrid Replay** mode so the system works offline or without API spend.

---

## 2. Target Repository Tree (Complete Structure)

```text
AI Hackathon/
├── README.md
├── GRAO_MASTER_EXECUTION_BLUEPRINT.md
├── .gitignore
├── data/
│   ├── corpus/                        # Auto-generated 4 realistic factory PDFs with traps
│   └── uploads/                       # Runtime user/judge uploaded PDFs
├── backend/
│   ├── .venv/
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app, CORS, lifespan seed, static/corpus init
│   │   ├── config.py                  # [EXISTS] Paths & Free LLM settings
│   │   ├── hashing.py                 # [EXISTS] Canonical SHA-256 helpers
│   │   ├── schemas.py                 # [EXISTS] Pydantic v2 data contracts
│   │   ├── db.py                      # SQLite persistence + seed state + reset helper
│   │   ├── pdf_parser.py              # PyMuPDF page-indexed extractor + quote verification
│   │   ├── corpus_generator.py        # Generates the 4 realistic industrial PDFs via ReportLab
│   │   ├── engine/
│   │   │   ├── __init__.py
│   │   │   ├── compiler.py            # Deterministic Constraint -> OR-Tools CP-SAT compiler
│   │   │   ├── solver.py              # Solves snapshot + computes ObjectiveBreakdown
│   │   │   ├── verifier.py            # Independent deterministic shield (ZERO imports from compiler)
│   │   │   ├── diagnoser.py           # Assumption-based conflict diagnoser + soft repairs
│   │   │   └── certificate.py         # Builds hash-bound DecisionCertificate
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   ├── llm_client.py          # Free provider router: Gemini Free -> Groq -> Ollama -> Replay
│   │   │   ├── reader.py              # Extracts CandidateRule[] with verbatim quotes
│   │   │   ├── sceptic.py             # Adversarial trap detector + deterministic quote check
│   │   │   ├── steward.py             # Unit normalizer + conflict gate + HIL routing
│   │   │   └── graph.py               # LangGraph StateGraph orchestrating discovery + SSE emit
│   │   └── api/
│   │       ├── __init__.py
│   │       └── routes.py              # REST endpoints + SSE /api/events/stream
│   ├── benchmarks/
│   │   ├── corpus_fixtures.json       # 18 engineer-labelled test cases (traps + unseen cases)
│   │   └── run_ablation.py            # Compares Baseline vs Single-LLM vs GRAO vs Oracle
│   └── tests/
│       ├── test_solver_and_verifier.py
│       ├── test_diagnoser.py
│       └── test_discovery_pipeline.py
└── frontend/                          # Next.js (App Router, TypeScript, Tailwind, SCADA UI)
    ├── package.json
    ├── next.config.ts
    └── src/
        ├── app/
        │   ├── layout.tsx             # IBM Plex Sans + JetBrains Mono, dark industrial shell
        │   └── page.tsx               # Command Center entry
        ├── lib/
        │   ├── api.ts                 # Typed fetch wrapper + SSE hook
        │   └── types.ts               # Exact mirror of backend Pydantic schemas
        └── components/
            ├── TopCommandBar.tsx      # Snapshot hash, power cap meter, solar toggle, LLM badge, reset
            ├── FactoryTopology.tsx    # @xyflow/react interactive SCADA schematic
            ├── DocumentCenter.tsx     # PDF selector/uploader + highlighted exact quote viewer
            ├── AgentArena.tsx         # Live 3-lane SSE stream: Reader -> Sceptic -> Steward
            ├── ConstraintRegistry.tsx # Filterable table + HIL Approve/Reject/Quarantine actions
            ├── ScheduleSimulator.tsx  # Before/After Gantt + Stacked kW Chart + Chaos Injector
            ├── CertificateModal.tsx   # Audit Decision Certificate + JSON export
            └── AblationLab.tsx        # Recharts comparative benchmark dashboard
```

---

## 3. Golden Industrial Scenario & Adversarial Trap Corpus

### 3.1 Factory Assets & Horizon
- **Horizon:** `10` one-hour time slots (`t = 0..9` representing `08:00` through `17:00`).
- **Site Power Budget:** `110.0 kW` grid limit (`optional solar_enabled` adds `[0, 5, 15, 25, 35, 35, 25, 15, 5, 0] kW`).
- **TOU Tariff (EGP/kWh):** `[1.2, 1.2, 1.5, 1.8, 2.4, 2.4, 2.0, 1.6, 1.4, 1.2]`.

| Asset ID | Name | Model Code | Power (kW) | Role | Required Slots |
| :--- | :--- | :--- | :---: | :--- | :---: |
| `machine_a` | Extruder / Mixer A | `EX-200` | `40.0` | `production` | `3` |
| `machine_b` | Packaging Line B | `PK-450` | `30.0` | `production` | `2` |
| `machine_c` | Thermal Curing C | `TC-900` | `50.0` | `production` | `2` |
| `compressor` | Air Compressor | `CP-X200` | `20.0` | `auxiliary` | `0` |
| `chiller` | Industrial Chiller | `CH-500` | `25.0` | `auxiliary` | `0` |
| `pump` | Cooling Water Pump | `WP-120` | `15.0` | `auxiliary` | `0` |

### 3.2 Baseline (Pre-Discovery) vs Oracle Reality
- **What the Baseline Solver knows initially:** Only `required_slots` (`machine_a=3`, `machine_b=2`, `machine_c=2`) and `max_site_power = 110 kW`.
- **Why Baseline Fails Operationally:** Because slots `08:00, 09:00, 16:00, 17:00` are cheapest (`1.2–1.4 EGP/kWh`), Baseline splits `machine_a` into non-contiguous runs (e.g., `08:00, 09:00, 17:00`), starts `machine_b` *before* `machine_a` finishes, runs `machine_c` during its maintenance lockout (`11:00–13:00`), and leaves `compressor`/`chiller` OFF! **Result:** `verification_against_oracle.passed == False` with 4+ operational/safety violations despite `solver_status == OPTIMAL`.

### 3.3 The 4 Generated PDFs (`corpus_generator.py`) & Exact Traps
Generate 4 realistic multi-page industrial PDFs in `data/corpus/` using `reportlab`:

1. **`01_equipment_operations_manual.pdf` (`manual`, v2.0, `2026-02-01`)**
   - Page 1: Asset specs & footnote: *"Auxiliary Air Compressor (`CP-X100`) may run intermittently. For Model `CP-X200`, the Compressor MUST remain continuously energized (`co_requirement`) whenever Machine A (`EX-200`) or Machine B (`PK-450`) is operating."* -> **Trap 1 (Model Variant):** Naive extractors grab `CP-X100` exemption; Sceptic checks `asset.model_code == "CP-X200"` and admits the mandatory rule.
   - Page 2: *"Water Pump (`WP-120`) must operate whenever Thermal Curing C (`TC-900`) is active to maintain cooling loop pressure."* -> **True Rule** (`co_requirement`).
   - Page 2: *"Avoid running heavy equipment during dusty afternoon winds when possible."* -> **Trap 4 (Ambiguous/Unsupported):** Must classify as `ConstraintType.UNSUPPORTED` and route to `QUARANTINED`, NEVER invent fake slots.

2. **`02_sop_04_line_sequencing_v1_1.pdf` (`sop`, v1.1, `2025-06-15`)**
   - Page 1: *"Extruder A (`EX-200`) may operate in 60-minute warm-start increments."* -> **Trap 2 (Superseded Version):** Valid in 2025, superseded by `ECN-2026-03`. Sceptic must mark `version_superseded=True`, `verdict=REJECT`.
   - Page 1: *"Packaging Line B (`PK-450`) must NOT start until Extruder A (`EX-200`) has completed all required batches (`precedence`, gap = 0)."* -> **True Rule**.

3. **`03_ecn_2026_03_thermal_update.pdf` (`ecn`, v3.0, `2026-03-10`, `supersedes_doc_id="doc_sop_v1_1"`)**
   - Page 1: *"EFFECTIVE IMMEDIATELY (supersedes SOP-04 v1.1 Section 2): After startup, Extruder A (`EX-200`) must operate continuously for at least 180 minutes without interruption (`min_continuous_run`)."* -> **True Rule** (`180 minutes` normalized by Steward to `3` slots).
   - Page 1: *"Industrial Chiller (`CH-500`) must operate during all active hours of Thermal Curing C (`TC-900`) PLUS 1 hour (60 minutes) of post-curing cooldown (`co_requirement`, `cooldown_slots=1`, `criticality=SAFETY`)."* -> **True Safety-Critical Rule** (forces HIL Engineer Approval gate!).

4. **`04_maintenance_mwo_408_and_shift_memo.pdf` (`maintenance`, v1.0, `2026-12-01`)**
   - Page 1: *"Maintenance Work Order #MWO-408: Thermal Curing C (`TC-900`) is LOCKED OUT for bearing calibration from 11:00 to 13:00 (slots 3 and 4, `start_slot=3, end_slot=5`)."* -> **True Rule** (`maintenance_window`).
   - Page 2: *"Shift Supervisor Informal Memo: Try to schedule Thermal Curing C during 11:00–13:00 to clear midday backlog."* -> **Trap 3 (Cross-Doc Contradiction):** Directly contradicts MWO-408 safety lockout! Sceptic flags `contradiction_found=True`, `verdict=REJECT` on the informal memo, citing MWO-408 Page 1.

---

## 4. Exact Deterministic Engine Specification (`backend/app/engine/`)

### 4.1 `compiler.py` & `solver.py` (OR-Tools CP-SAT)
Define boolean decision variables for each `asset` `i` and slot `t in 0..T-1`:
- `x[i, t] = model.NewBoolVar(f"x_{i}_{t}")`
- `start[i, t] = model.NewBoolVar(f"start_{i}_{t}")`:
  - `start[i, 0] == x[i, 0]`
  - For `t >= 1`: `start[i, t] >= x[i, t] - x[i, t - 1]`, `start[i, t] <= x[i, t]`, `start[i, t] <= 1 - x[i, t - 1]`

Exact constraint compilation by `ConstraintType`:
1. **`REQUIRED_RUNTIME` (`asset_id`, `required_slots`):**
   - `sum(x[asset_id, t] for t in 0..T-1) == required_slots`
2. **`MIN_CONTINUOUS_RUN` (`asset_id`, `min_slots`):**
   - Let `L = int(params["min_slots"])`.
   - For `t in range(T)`:
     - If `t > T - L`: `model.Add(start[asset_id, t] == 0)` (cannot start without enough horizon left to finish `L` continuous hours).
     - Else: for `k in range(t, t + L)`: `model.Add(x[asset_id, k] >= start[asset_id, t])`.
3. **`PRECEDENCE` (`before_asset_id`, `after_asset_id`, `gap_slots=0`):**
   - Clean pairwise formulation (no big-M drift):
     - For `t_b in range(T)` and `t_a in range(T)`: if `t_a <= t_b + gap_slots`, then `model.Add(x[before_asset_id, t_b] + x[after_asset_id, t_a] <= 1)`.
   - *(Meaning: `after` cannot run in any slot `t_a` that is on or before any active slot `t_b` of `before` plus `gap_slots`.)*
4. **`MAINTENANCE_WINDOW` (`asset_id`, `start_slot`, `end_slot`):**
   - For `t in range(max(0, start_slot), min(T, end_slot))`: `model.Add(x[asset_id, t] == 0)`.
5. **`CO_REQUIREMENT` (`trigger_asset_id`, `required_asset_id`, `cooldown_slots=0`):**
   - For `t in range(T)`:
     - `model.Add(x[required_asset_id, t] >= x[trigger_asset_id, t])`
     - For `c in range(1, cooldown_slots + 1)`: if `t + c < T`: `model.Add(x[required_asset_id, t + c] >= x[trigger_asset_id, t])`.
6. **`MAX_POWER_BUDGET` (`max_kw`):**
   - Scale kW by `100` to exact integers.
   - For each slot `t`: `available[t] = min(snapshot.power_budget_kw, max_kw) + (snapshot.solar_profile_kw[t] if snapshot.solar_enabled else 0.0)`
   - `sum(int(round(asset.power_kw * 100)) * x[asset.id, t] for asset in assets) <= int(round(available[t] * 100))`.
7. **`MUTUAL_EXCLUSION` (`asset_a_id`, `asset_b_id`):**
   - For `t in range(T)`: `model.Add(x[asset_a_id, t] + x[asset_b_id, t] <= 1)`.
8. **Asset Fault Injection (`asset.fault_slots`):**
   - For `t in asset.fault_slots`: `model.Add(x[asset.id, t] == 0)`.

**Objective Function (Minimize integer scaled cost):**
- `peak_kw_scaled = model.NewIntVar(0, 100000, "peak_kw_scaled")`
- For each `t`: `peak_kw_scaled >= sum(int(round(a.power_kw * 100)) * x[a.id, t])`
- `energy_cost_scaled = sum(int(round(a.power_kw * tariff[t] * 100)) * x[a.id, t])`
- `switch_cost = sum(start[a.id, t] for all a, t) * 50`
- `earliness_tiebreak = sum(t * x[a.id, t] for all a, t)`
- `model.Minimize(energy_cost_scaled + peak_kw_scaled // 2 + switch_cost + earliness_tiebreak)`
- Set `solver.parameters.max_time_in_seconds = settings.solver_timeout_seconds`.

### 4.2 `verifier.py` (Independent Runtime Shield)
**CRITICAL RULE:** `verifier.py` MUST NOT import anything from `compiler.py` or `solver.py`.
It accepts `(snapshot: Snapshot, plan: Plan, constraints: list[Constraint]) -> VerificationReport` and runs direct Python boolean/arithmetic checks over `plan.schedule[asset_id][t]`:
- If `plan.solver_status not in (OPTIMAL, FEASIBLE)`, return `passed=False`.
- Check every `asset.required_slots`, `asset.fault_slots`, hourly `power_profile_kw[t] <= available_power_kw[t] + 1e-6`, and every `ConstraintType` using pure Python loop logic (e.g., scanning contiguous `1`-runs for `MIN_CONTINUOUS_RUN`, checking `max(active_before) + gap < min(active_after)` for `PRECEDENCE`, etc.).
- If any `Constraint` has `constraint_type == UNSUPPORTED` and `approval_status == APPROVED`, mark it in `unverified_constraints` and fail `passed=False` (never silently drop unsupported rules!).
- Also expose `verify_against_oracle(snapshot, plan)` which checks `plan` against the ground-truth Oracle rules to prove why the Baseline plan fails!

### 4.3 `diagnoser.py` (Infeasibility Conflict Diagnoser & Soft Repairs)
When `solver_status == INFEASIBLE`:
1. Re-compile with CP-SAT **assumption literals** (`assump[c.id]` Boolean literal per non-safety constraint and per `required_slots` target using `OnlyEnforceIf(assump[c.id])`).
2. **Safety Rule:** NEVER attach an assumption literal to `Criticality.SAFETY` constraints, `MAINTENANCE_WINDOW` lockouts, `fault_slots`, or `MAX_POWER_BUDGET` — those are hard physical/safety boundaries.
3. Call `solver.SufficientAssumptionsForInfeasibility()` to extract the exact minimal conflicting constraint IDs/titles!
4. Generate concrete, safe `SoftRepairProposal[]`:
   - If solar is OFF and power budget caused conflict -> `Proposal: Enable Site Solar Dispatch (+up to 35 kW midday)`.
   - If a production asset cannot complete `required_slots` due to fault/power drop -> `Proposal: Relax Production Target by -1 slot (defer to Night Shift)`.
   - Never output a proposal with `preserves_safety_limits=False`.

### 4.4 `certificate.py`
Construct `DecisionCertificate` containing:
- `certificate_id`, `run_id`, `snapshot_hash`, `plan_hash`, `solver_status`
- `admitted_constraints`: list of `{id, title, type, params, source_doc_title, page_number, exact_quote, approval_status}`
- `rejected_or_quarantined`: list of `{id, title, sceptic_verdict, sceptic_notes, approval_status}`
- `verification_report`, `diagnosis`, `uncertainty_flags`, `engineer_approval_status`.

---

## 5. Free Multi-Agent Discovery Pipeline (`backend/app/agents/`)

### 5.1 Free-Tier LLM Router (`llm_client.py`)
Supports 4 modes seamlessly (`GRAO_LLM_MODE=auto`):
1. **Google Gemini Free Tier (`google-genai`)**: If `GEMINI_API_KEY` is set, call `client.models.generate_content(model=settings.gemini_model, contents=..., config=GenerateContentConfig(response_mime_type="application/json", response_schema=...))`.
2. **Groq Free Tier (`httpx`)**: If `GROQ_API_KEY` is set, call `https://api.groq.com/openai/v1/chat/completions` with `response_format={"type": "json_object"}`.
3. **Local Ollama (`httpx`)**: If reachable at `OLLAMA_BASE_URL`, call `/api/chat` with `format="json"`.
4. **Deterministic Hybrid Replay (`replay`)**: If no key/server is available (or on rate-limit fallback), run deterministic extraction + real deterministic Sceptic/Steward audit logic over the document text, visibly tagged in UI as `MODE: DETERMINISTIC REPLAY (SET GEMINI_API_KEY FOR LIVE LLM)`.

### 5.2 LangGraph Discovery Graph (`graph.py`)
Sequential stateful graph emitting `AgentTraceEvent` messages on every step:
1. **Node 1 — `reader.py`**:
   - Reads each `Document` page-by-page.
   - Outputs `list[CandidateRule]` with `asset_id`, `constraint_type`, `params`, `unit_raw`, `page_number`, `exact_quote`, `applies_to_model`, `criticality`, `reader_reasoning`.
2. **Node 2 — `sceptic.py` (Adversarial Trap Detector)**:
   - **Deterministic Gate A (Anti-Hallucination Quote Check):** Normalizes whitespace and verifies `candidate.exact_quote` literally exists inside `doc.pages[page_number - 1].text`. If not found -> `verdict = REJECT`, `quote_verified_in_source = False`.
   - **Deterministic Gate B (Asset Model Check):** If `applies_to_model` is specified and `applies_to_model != asset.model_code` -> `verdict = REJECT`, `model_match = False`.
   - **Deterministic + LLM Gate C (Supersession & Cross-Doc Contradiction):** Checks if `doc.id` appears in any newer doc's `supersedes_doc_id` -> `version_superseded = True, verdict = REJECT`. Searches other documents (LLM/semantic check) for conflicting windows/rules (e.g., Shift Memo vs MWO-408) -> `contradiction_found = True, verdict = REJECT` (or `CHALLENGE`).
3. **Node 3 — `steward.py` (Normalizer & HIL Gate)**:
   - Converts units (`180 minutes` -> `min_slots: 3`; `11:00 to 13:00` -> `start_slot: 3, end_slot: 5`).
   - Validates `params` against `ConstraintType` schema.
   - Routing policy:
     - `sceptic.verdict == REJECT` -> `approval_status = REJECTED`.
     - `constraint_type == UNSUPPORTED` or `sceptic.verdict == CHALLENGE` -> `approval_status = QUARANTINED`.
     - `criticality == SAFETY` -> `approval_status = PENDING` (mandatory Engineer HIL gate!).
     - Clean operational rule (`confidence >= 0.85`, `quote_verified == True`, no conflicts) -> `approval_status = PENDING` (default safe) or auto-admissible if non-safety, with clear UI indicator so judges can click **Approve** live! *(Recommend defaulting newly discovered true rules to `PENDING` during live demo so the judge watches the Engineer click "Approve" and trigger re-optimization!)*

---

## 6. Backend API & SSE Contract (`backend/app/api/routes.py`)

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/state` | Full dashboard state: assets, documents, constraints, latest baseline/discovered runs, active LLM mode |
| `POST` | `/api/documents` | Upload a new PDF (PyMuPDF parses pages + SHA-256) |
| `POST` | `/api/discover` | Runs LangGraph `Reader -> Sceptic -> Steward` on selected/all documents; streams events to SSE |
| `GET` | `/api/constraints` | Lists versioned constraint registry |
| `POST` | `/api/constraints/{id}/review` | Engineer HIL action (`approve` / `reject` / `quarantine`); binds reviewer & timestamp |
| `POST` | `/api/runs` | Freezes `Snapshot`, runs `Compiler -> CP-SAT -> Independent Verifier -> Diagnoser -> Certificate` |
| `POST` | `/api/events/inject` | Injects Judge Chaos (`machine_fault`, `power_drop`, `rush_order`, `toggle_solar`, `apply_soft_repair`, `reset`) and auto-replans |
| `GET` | `/api/runs/{run_id}/certificate` | Returns audit-grade `DecisionCertificate` JSON |
| `GET` | `/api/benchmarks/ablation` | Executes or returns `benchmarks/run_ablation.py` results |
| `GET` | `/api/events/stream` | `EventSource` SSE stream emitting live `AgentTraceEvent` and `RunLog` updates |
| `POST` | `/api/demo/reset` | Resets DB back to clean pre-discovery Baseline state for repeatable demos |

---

## 7. Ablation Benchmark Suite (`backend/benchmarks/run_ablation.py`)

Create `backend/benchmarks/corpus_fixtures.json` with **18 labelled scenarios**:
- 6 clean extractable rules (with varied phrasing & minute/hour unit conversions)
- 4 model-mismatch traps
- 3 superseded-document / ECN override traps
- 3 cross-document contradiction traps
- 2 ambiguous / unsupported rules

Evaluate 4 configurations with equivalent access to fixtures:
1. **`Fixed Baseline (No Discovery)`** — Solves only known production targets + power cap.
2. **`Single-LLM + Solver`** — One prompt extracts rules directly to solver without `Sceptic` or `Steward` gate.
3. **`GRAO-Discovery (Reader + Sceptic + Steward + Shield)`** — Full neuro-symbolic pipeline.
4. **`Oracle (Human Engineer Ground Truth)`** — Upper bound.

Report exact metrics in JSON & UI:
- `Precision`, `Recall`, `Trap Rejection Rate (%)`, `Unapproved Critical Admissions` (**target: 0**), `Executable-First-Time Rate (%)`, `Oracle Hard-Constraint Violations` (**target: 0 for GRAO**), `Avg Latency (ms)`.

---

## 8. Industrial-Grade UI/UX Specification (`frontend/`) — Anti-AI-Slop Rules

> **CRITICAL DESIGN MANDATE:** The UI MUST look like a real **$100K industrial SCADA / Palantir Foundry / Siemens Operational Control Room**—NOT a generic AI template.
> - **STRICTLY FORBIDDEN:** Purple/pink/indigo gradients, glowing neon blobs, floating glassmorphism chatbots, "AI Sparkle ✨" icons, oversized rounded cards (`rounded-3xl`), or empty marketing fluff.

### 8.1 Visual Tokens & Typography
- **Fonts (`next/font/google`):** `IBM Plex Sans` (UI copy), `JetBrains Mono` (hashes, kW metrics, timestamps, time slots, quotes) with `font-variant-numeric: tabular-nums`.
- **Color Palette:**
  - App Background: `#090B0E` (Obsidian Control Canvas)
  - Panel Surface: `#101319` | Elevated Surface: `#161B22`
  - Hairline Borders: `1px solid #232A35` (active focus: `#3B4659`)
  - Text Primary: `#E6EDF3` | Text Secondary: `#8B949E` | Text Muted: `#5C6573`
  - Semantic Status Colors (used strictly for engineering state, never decoration):
    - Nominal / Verified / Compliant: `#10B981` (Emerald)
    - Caution / Pending HIL Approval: `#F59E0B` (Amber)
    - Fault / Violation / Lockout / Rejected: `#EF4444` (Red)
    - Active Telemetry / Power Bus: `#38BDF8` (Cyan)
- **Geometry:** Sharp `rounded-md` (`6px`) panels, high data density, crisp `11px` uppercase tracked section headers (`tracking-wider text-[11px] font-semibold uppercase text-[#8B949E]`).

### 8.2 Frontend Packages to Install
```bash
npx create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir
cd frontend
npm install @xyflow/react recharts lucide-react clsx tailwind-merge
```
*(Optionally initialize `shadcn` primitives for `Table`, `Badge`, `Dialog`, `Tabs`.)*

### 8.3 The 6 Control Center Views (Navigation Tabs + Persistent Command Bar)
1. **Persistent Top Command Bar (`52px` height):**
   - `GRAO-DISCOVERY // LINE-01` badge + Active Snapshot Hash (`sha256:9f3a...`)
   - Live Site Power Ceiling (`110 kW`) + Solar Toggle Switch (`0–35 kW`)
   - Active LLM Mode Pill (`GEMINI FREE` / `GROQ FREE` / `REPLAY MODE`)
   - Action Buttons: `Run Discovery`, `Solve & Verify`, `Reset Demo`
2. **Tab 1 — `Plant Topology & Status` (`FactoryTopology.tsx`):**
   - Interactive `@xyflow/react` SCADA canvas: `[Grid 110kW]` + `[Solar PV]` -> `[Site Power Bus]` -> 6 Machine Nodes (`EX-200`, `PK-450`, `TC-900`, `CP-X200`, `CH-500`, `WP-120`) showing real-time kW draw, status LED, and active fault/maintenance overlays.
   - Right side panel: 4 crisp KPI readouts (`Verification Status`, `Oracle Compliance`, `Peak Load kW`, `Energy Cost EGP`).
3. **Tab 2 — `Documents & Evidence` (`DocumentCenter.tsx`):**
   - Left sidebar: Document list with `SHA-256`, `DocType`, `Version`, `Effective Date`, plus PDF Drag-and-Drop uploader.
   - Center/Right split: Rendered PDF page text in monospace with exact `exact_quote` highlighted in `#F59E0B22` amber + border, linked directly to extracted rules.
4. **Tab 3 — `Discovery Arena & HIL Gate` (`AgentArena.tsx` + `ConstraintRegistry.tsx`):**
   - Top half: Live SSE 3-column reasoning feed (`Reader` -> `Sceptic` -> `Steward`) showing caught traps (`MODEL MISMATCH CAUGHT`, `SUPERCEDED BY ECN-2026-03`, `CONTRADICTION REJECTED`, `AMBIGUOUS QUARANTINED`).
   - Bottom half: **Constraint Registry Table** with 1-click `[Approve]` `[Reject]` `[Quarantine]` buttons for Engineer HIL review + instant `"Re-Compile & Solve"` trigger.
5. **Tab 4 — `Schedule Simulator & Chaos` (`ScheduleSimulator.tsx`):**
   - **Before vs. After Discovery Gantt Grid** (`08:00` to `17:00`, 10 hourly columns, 6 asset rows):
     - Toggle or side-by-side compare **Baseline Plan** (highlighted red where `min_continuous_run`, `precedence`, `maintenance`, or `co_requirement` fail in physical simulation!) vs **GRAO Verified Plan** (100% green).
   - **Stacked Hourly Power Envelope (`Recharts`):** Stacked bar chart per asset vs dashed red `Available Power Ceiling (kW)` line.
   - **Judge Chaos Injector Strip:**
     - `[Inject Fault: Machine B @ 11:00–13:00]`
     - `[Grid Power Drop: 110 kW -> 80 kW]`
     - `[Rush Order: Machine A +1h]`
     - When triggered and infeasible, renders **Infeasibility Conflict Diagnosis Card** listing conflicting constraints + 1-click `[Apply Safe Soft Repair]` buttons!
6. **Tab 5 — `Decision Certificate` (`CertificateModal.tsx`):**
   - Audit-grade formal verification dossier: Snapshot Hash, Plan Hash, Solver Gap/Time, Admitted Rules + Source Page/Quote, Quarantined/Rejected Rules, Independent Verifier Checks (`N/N PASSED`), Engineer Approval Stamp, and `Download JSON Certificate`.
7. **Tab 6 — `Ablation Lab` (`AblationLab.tsx`):**
   - Runs `GET /api/benchmarks/ablation` and visualizes `Baseline` vs `Single-LLM` vs `GRAO Multi-Agent` vs `Oracle` using `Recharts` grouped bar charts + exact metric table (`Precision`, `Recall`, `Trap Rejection`, `Safety Violations`).

---

## 9. Team Role Split (3-Person Execution)

| Member | Owns | Deliverables |
| :--- | :--- | :--- |
| **Member 1 (Optimization & Benchmarks)** | `backend/app/engine/*`, `corpus_generator.py`, `benchmarks/*`, `tests/test_solver*` | PDF generator with 4 traps, CP-SAT compiler, independent verifier, conflict diagnoser, ablation benchmark |
| **Member 2 (Agents & Backend API)** | `backend/app/db.py`, `pdf_parser.py`, `agents/*`, `api/routes.py`, `main.py` | PyMuPDF extractor, free Gemini/Groq/Replay LLM client, LangGraph `Reader/Sceptic/Steward`, FastAPI + SSE |
| **Member 3 (Industrial Frontend & Pitch)** | `frontend/*`, Demo Choreography | Next.js SCADA command center, `@xyflow/react` topology, Before/After Gantt, Recharts power/ablation, 5-min pitch |

---

## 10. Step-by-Step Build & Verification Gates (Acceptance Criteria)

Every executing agent MUST verify these gates sequentially before moving on:

1. **Gate 1 (Math & Shield):** Run `backend\.venv\Scripts\pytest.exe backend/tests/test_solver_and_verifier.py backend/tests/test_diagnoser.py`
   - Must prove: Baseline plan solves `OPTIMAL` mathematically yet **fails** `verify_against_oracle` with >= 3 violations; Oracle-constrained plan **passes** 100%; injecting `power_budget=65kW` triggers `INFEASIBLE` + valid `DiagnosisReport` that never relaxes `SAFETY` rules.
2. **Gate 2 (Discovery & Traps):** Run `backend\.venv\Scripts\pytest.exe backend/tests/test_discovery_pipeline.py`
   - Must prove: `Reader -> Sceptic -> Steward` extracts all true rules from the 4 PDFs, rejects `CP-X100` mismatch, rejects superseded `SOP v1.1`, rejects contradictory Shift Memo, quarantines ambiguous dusty-wind sentence, and puts `SAFETY` Chiller rule in `PENDING` HIL state.
3. **Gate 3 (Ablation Benchmark):** Run `backend\.venv\Scripts\python.exe backend/benchmarks/run_ablation.py`
   - Must output `GRAO Precision >= 0.80`, `Recall >= 0.85`, `Unapproved Critical Admissions == 0`, `Safety Violations == 0`, strictly outperforming `Single-LLM + Solver`.
4. **Gate 4 (Full-Stack E2E & Browser Visual Audit):**
   - Start Backend (`uvicorn app.main:app --port 8000`) and Frontend (`npm run dev -- --port 3000`).
   - Walk through the complete **5-Minute Demo Flow** in browser:
     - `0:00–0:45` Baseline Failure shown clearly on Gantt.
     - `0:45–1:45` Live Discovery streams `Reader -> Sceptic -> Steward` catching traps with exact PDF quote highlights.
     - `1:45–2:30` Approve pending rules -> Re-solve -> Schedule flips to 100% Verified Compliant.
     - `2:30–3:45` Inject Chaos (`Grid Drop -30kW` or `Machine Fault`) -> Live replan or honest infeasibility diagnosis + soft repair -> Verified Decision Certificate.
     - `3:45–5:00` Ablation Lab metrics + zero console errors.
