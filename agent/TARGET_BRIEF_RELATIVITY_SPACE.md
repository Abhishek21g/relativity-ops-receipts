# Relativity Space — Target Brief (Phase 1)

**Company:** [relativityspace.com](https://www.relativityspace.com/) · HQ Long Beach, CA (The Wormhole)  
**GitHub:** `RelativitySpace` — **0 public engineering repos** → **NO PR TRACK**  
**Product (independent):** Print-to-Launch Ops Receipts → `github.com/Abhishek21g/relativity-ops-receipts`  
**Demo site:** `enaguthi.com/relativity-ops-receipts/site/`  
**Workspace:** `~/releativyspace` (or `~/Documents/relativity-space`)  
**Branch convention:** `feature/`, `abhishek/` — no `codex/`, no `claude/`

---

## Strategic context (why this product, why now)

### Relativity's public bet (2026 inflection)

| Pillar | Public signal | Software implication |
|--------|---------------|----------------------|
| **Terran R** | Reusable medium-heavy lift; second stage shipped Long Beach → Stennis (May 2026) | Integration + logistics DAG is live, not slideware |
| **Stargate 4G** | Horizontal metal AM; 100× fewer parts; <60 day build cycles | Print-cell scheduling dominates critical path |
| **Software-defined manufacturing** | AI-driven print optimization; in-process monitoring | As-built telemetry must bind to flight release |
| **Terrestrial Software** | Factory Platform builds MES + workflow orchestration from scratch | Multi-week state machines, human escalation, rollback |
| **Scale moment** | 1,455 flight parts released in May 2026 | Release-wave coordination is the ops bottleneck |

### May 2026 milestone DAG (public facts → synthetic scenario anchors)

```
DESIGN          1,455 flight parts released → unlock S1 avionics/harness/fluids manufacturing
BUILD           S2 integration complete (fluids, brackets, avionics, harnesses, valves, raceway)
                → transport fixtures → adapters → wrap → checkout
LOGISTICS       Factory → Port of Long Beach → sea vessel → NASA Stennis
TEST (parallel) Aeon V S2 engine qual complete; A2 stand ECS startup; LOX flush
LAUNCH SITE     LC-16 water tower 305 ft; HIF bridge crane; pad readiness
```

**We anchor the bundled demo on BUILD + LOGISTICS + DESIGN release wave** — not proprietary CAD, weld counts, or engine parameters.

### Software products we anchor on (public only)

| Layer | Native constraint hooks |
|-------|-------------------------|
| **Factory Platform (MES)** | Work orders, print scheduling, multi-week workflows, retry/escalation |
| **Data platform** | Spark, Iceberg, DuckDB, Postgres — test data + manufacturing analytics (job stack) |
| **Ground systems** | Stennis stand readiness, ECS/fluids checkout before prop load |
| **Stargate / AM** | Print cell, alloy/process profile, in-process quality (synthetic genome) |

---

## Product — Print-to-Launch Ops Receipts

### CLI surface

```
relops plan   --profile <yaml>              # build manifest + milestone DAG
relops run    --manifest <json>               # simulate lifecycle timeline
relops doctor --receipt <json>                # constraint lint (gates, queues, ordering)
relops report --receipt <json> [--json]       # human + machine receipt
```

Optional flags (stretch / impossible demo):

```
relops run    --compile-genome                 # attach synthetic print-genome chain per part
relops doctor --strict                         # fail on WARN-level revision drift
```

### Subcommands map to Terrestrial Software story

| Command | Factory operator story | Hiring manager story |
|---------|------------------------|----------------------|
| **plan** | Part ID, print cell, alloy profile, flight-release gate, integration milestone | Shows we read Factory Platform job pain: hundreds of interdependent steps |
| **run** | Simulated weeks-long timeline on bundled DAG | Critical-path slack without their MES |
| **doctor** | Catch release-without-NDT, queue overrun, transport miss | Automated decision-making with audit trail (their words) |
| **report** | Export receipt for TRR / ship readiness review | Portable JSON artifact — receipt discipline from Tinker Workbench lineage |

---

## The impossible idea — Powder-to-Pad Flight Release Compiler

### What makes it "impossible"

Relativity publicly aims to:

1. **Print entire rocket structures** with Stargate (120 ft horizontal builds, directed energy deposition)
2. **Run a software-defined factory** where AI optimizes print in real time
3. **Ship stages on calendar** (S2 to Stennis, May 2026) while releasing **1,455 flight parts/month**
4. **Eventually print on Mars** with the same ERP / factory OS stack

The impossible coordination problem: **traditional aerospace proves airworthiness with decades of tooling and paper**. Relativity's model requires a **compilable digital thread** — each additive part carries a *process genome* (cell, alloy, revision, NDT attestation) that must chain into vehicle-level flight release *at factory rate*.

No outsider has their telemetry. But we can prove **the receipt discipline exists** on a synthetic DAG:

```
powder_lot → print_job → in_process_checkpoint → NDT → flight_release → integration_mate → stage_gate → transport_window
```

**Compiler metaphor:** `plan` is the IR (manifest DAG); `run` is the schedule pass; `doctor` is the verifier; `report` is the object file (receipt JSON).

### Demo modes

| Mode | Profile | What it proves |
|------|---------|----------------|
| **Core (v0.1)** | `examples/stennis-ship.yaml` | Second-stage-ship scenario — May 2026-shaped milestones |
| **Impossible (site hero)** | `examples/powder-to-pad-compiler.yaml` | Full genome chain across 60+ synthetic parts; strict doctor |
| **Release wave** | `examples/flight-part-wave.yaml` | 1,455-part/month *rate* modeled as batch release + downstream unlock pressure |

All profiles use **synthetic part IDs** (e.g. `S2-THRUST-RING-001`), not Terran R drawings.

---

## Proposed milestone DAG (synthetic — `stenis-ship` scenario)

### Node types

| Type | Prefix | Example |
|------|--------|---------|
| `design_release` | `DR` | `DR-AVIONICS-HARNESS-BUNDLE` |
| `print_job` | `PJ` | `PJ-THRUST-STRUCTURE-AFT` |
| `ndt_gate` | `NDT` | `NDT-UT-THRUST-RING` |
| `flight_release` | `FR` | `FR-THRUST-STRUCTURE-AFT` |
| `integration` | `INT` | `INT-S2-FLUIDS-INSTALL` |
| `checkout` | `CHK` | `CHK-S2-FINAL-FACTORY` |
| `transport` | `TRN` | `TRN-S2-SEA-STENNIS` |
| `test_stand_prep` | `TSP` | `TSP-A2-ECS-READY` (parallel track) |

### Bundled DAG (subset — 24 nodes, 31 edges)

```mermaid
flowchart TD
  subgraph design [Design Release Wave]
    DR1[DR-S2-STRUCTURE-PKG]
    DR2[DR-S2-AVIONICS-PKG]
    DR3[DR-S2-FLUIDS-PKG]
  end

  subgraph print [Print Cells]
    PJ1[PJ-THRUST-RING - Cell A]
    PJ2[PJ-AFT-DOME - Cell B]
    PJ3[PJ-FEEDLINE-LOX - Cell A]
  end

  subgraph quality [Quality Gates]
    NDT1[NDT-UT-THRUST-RING]
    NDT2[NDT-UT-AFT-DOME]
    FR1[FR-THRUST-RING]
    FR2[FR-AFT-DOME]
  end

  subgraph integration [Stage 2 Integration]
    INT1[INT-THRUST-STRUCTURE]
    INT2[INT-FLUIDS-SYSTEMS]
    INT3[INT-AVIONICS-HARNESSES]
    INT4[INT-RACEWAY-HARDWARE]
    CHK[CHK-S2-FACTORY-FINAL]
  end

  subgraph ship [Logistics]
    TRN1[TRN-PORT-LB]
    TRN2[TRN-SEA-STENNIS]
  end

  DR1 --> PJ1
  DR1 --> PJ2
  PJ1 --> NDT1 --> FR1
  PJ2 --> NDT2 --> FR2
  FR1 --> INT1
  DR3 --> PJ3
  PJ3 --> INT2
  DR2 --> INT3
  INT1 --> INT4
  INT2 --> INT4
  INT3 --> INT4
  INT4 --> CHK --> TRN1 --> TRN2
```

### Timing model (deterministic simulator)

Each node `n` has:

```
duration_h(n)           # from profile YAML (ASSUMPTION bands)
earliest_start(n)       # max(earliest_end(pred) for pred in predecessors)
scheduled_start(n)      # from run() — may be delayed by resource contention
scheduled_end(n)        = scheduled_start(n) + duration_h(n)
slack_h(n)              = latest_start(n) - scheduled_start(n)   # critical path method
```

**Resource pools:**

```
print_cell:   {A, B, C}     capacity 1 job per cell at a time
integration_bay: {S2-BAY-1}  capacity 2 parallel mates
transport:    {TRUCK, VESSEL}  sequential
```

**Print queue model:**

```
queue_wait_h(job) = max(0, cell_busy_until[cell] - job_ready_at)
cell_busy_until[cell] = job_start + duration_h(job)
```

**Release wave pressure (optional profile field):**

```
parts_released_this_month: 1455        # ASSUMPTION — public May 2026 figure
demo_subset_parts: 42                  # nodes in our DAG
downstream_unlock_delay_h: f(queue_depth)  # synthetic congestion
```

### Critical path output

```
critical_path: ordered list of nodes with slack_h == 0
critical_path_slack_h: min(slack_h) across all nodes  # negative => miss
milestone_target: TRN-SEA-STENNIS must complete by transport_window_end
```

---

## Doctor rules (minimum 22 for MVP — propose before coding)

| Rule ID | Severity | Trigger | Maps to public pain |
|---------|----------|---------|---------------------|
| `FLIGHT_RELEASE_WITHOUT_NDT` | FAIL | `FR` completes before matching `NDT` on same part lineage | Quality gate bypass |
| `NDT_WITHOUT_PRINT_COMPLETE` | FAIL | `NDT` starts before `PJ` ends | Out-of-order workflow |
| `PRINT_QUEUE_OVERRUN` | FAIL/WARN | `queue_wait_h > max_queue_wait_h` for any print job | Stargate cell saturation |
| `PRINT_CELL_DOUBLE_BOOK` | FAIL | overlapping jobs on same cell | Scheduler bug |
| `AS_BUILT_REVISION_DRIFT` | FAIL | `as_built_rev != design_rev` at `FR` or `INT` | Software-defined AM drift |
| `SIM_VS_RELEASE_REVISION_DRIFT` | WARN/FAIL | sim profile rev ≠ flight release rev at mate | Digital thread break |
| `HARNESS_RELEASE_OUT_OF_ORDER` | FAIL | `INT-AVIONICS` starts before `DR-AVIONICS` + dependent `FR` | May 2026 harness release ordering |
| `FLUIDS_BEFORE_STRUCTURE` | FAIL | fluids integration before thrust structure mate complete | Integration sequence |
| `INTEGRATION_BEFORE_FLIGHT_RELEASE` | FAIL | `INT` on part without `FR` | Flight readiness |
| `STAGE_TRANSPORT_WINDOW_MISS` | FAIL | `TRN-SEA-STENNIS` end > `transport_window_end` | S2 ship deadline |
| `FACTORY_CHECKOUT_INCOMPLETE` | FAIL | transport starts before `CHK` passes | May 2026 checkout narrative |
| `TRANSPORT_BEFORE_PORT_STAGING` | FAIL | sea leg before port load | Logistics ordering |
| `MISSING_PRINT_GENOME` | FAIL | `--compile-genome` and part lacks genome record | Impossible compiler mode |
| `GENOME_CHAIN_BROKEN` | FAIL | genome parent hash ≠ predecessor attestation | Powder-to-pad chain |
| `ALLOY_PROCESS_MISMATCH` | WARN | part mated with wrong `alloy_profile_id` | Process control |
| `RELEASE_WAVE_BACKLOG` | WARN | simulated queue depth exceeds `max_wave_backlog` | 1,455 parts/month pressure |
| `CRITICAL_PATH_NEGATIVE_SLACK` | FAIL | `critical_path_slack_h < 0` | Schedule infeasible |
| `GATE_SIGNOFF_MISSING` | FAIL | node requires `signoff: [role]` not satisfied | Human escalation path |
| `ROLLBACK_WITHOUT_RETRY_PLAN` | WARN | failed node retried without `retry_policy` | Factory Platform job: graceful failure |
| `TEST_STAND_NOT_READY` | WARN | `TRN` completes before parallel `TSP` node | Stennis A2 stand prep |
| `ASSUMPTION_STALE` | INFO | profile `assumption_expiry` passed | Receipt hygiene |
| `ITAR_SENSITIVE_FIELD` | FAIL | manifest contains blocked field patterns | Guardrail (no real ITAR data) |

Target: **22+ pytest** — one test file per rule cluster + schema validation + DAG cycle detection.

---

## Profile YAML schema (v0.1)

```yaml
profile_id: stennis-ship
scenario: second_stage_factory_to_stennis    # synthetic
labels: [DEMO, NOT_RELATIVITY_OFFICIAL, SYNTHETIC_DAG]

transport_window:
  earliest_depart_h: 336                     # ASSUMPTION: 14 days from t0
  latest_depart_h: 504                       # ASSUMPTION: 21 days — miss = doctor FAIL

release_wave:
  parts_released_month: 1455                 # public May 2026
  demo_subset: 42
  max_wave_backlog: 12

print_cells:
  - { id: A, name: stargate-cell-a, max_queue_wait_h: 72 }
  - { id: B, name: stargate-cell-b, max_queue_wait_h: 72 }
  - { id: C, name: stargate-cell-c, max_queue_wait_h: 96 }

alloy_profiles:
  - { id: Al-LP-DED-01, label: "ASSUMPTION — generic Al DED class" }

nodes:
  - id: PJ-THRUST-RING
    type: print_job
    cell: A
    alloy_profile: Al-LP-DED-01
    duration_h: 120
    design_rev: R3
    predecessors: [DR-S2-STRUCTURE-PKG]

  - id: NDT-UT-THRUST-RING
    type: ndt_gate
    method: UT
    duration_h: 8
    predecessors: [PJ-THRUST-RING]

  - id: FR-THRUST-RING
    type: flight_release
    duration_h: 4
    predecessors: [NDT-UT-THRUST-RING]

  - id: TRN-SEA-STENNIS
    type: transport
    duration_h: 168
    predecessors: [CHK-S2-FACTORY-FINAL]

constraints:
  max_queue_wait_h: 72
  require_genome_chain: false              # true in powder-to-pad-compiler.yaml
  twin_tolerance_rev: exact
```

---

## Receipt JSON schema (sketch)

```json
{
  "run_id": "uuid",
  "profile_id": "stenis-ship",
  "generated_at": "ISO-8601",
  "labels": ["DEMO", "NOT_RELATIVITY_OFFICIAL", "SYNTHETIC_DAG"],
  "constraints": { "total": 17, "passed": 12, "failed": 3, "warned": 2 },
  "doctor_findings": [
    {
      "rule_id": "STAGE_TRANSPORT_WINDOW_MISS",
      "severity": "FAIL",
      "node_id": "TRN-SEA-STENNIS",
      "observed_end_h": 522,
      "threshold_h": 504,
      "message": "Sea transport completes after latest depart window"
    }
  ],
  "timeline_summary": {
    "t0_h": 0,
    "critical_path": ["PJ-THRUST-RING", "NDT-UT-THRUST-RING", "FR-THRUST-RING", "INT-THRUST-STRUCTURE", "..."],
    "critical_path_slack_h": -18,
    "makes_transport_window": false
  },
  "genome_chain": {
    "enabled": false,
    "parts_attested": 0,
    "chain_intact": null
  },
  "assumptions": [
    "synthetic_part_graph",
    "duration_bands_assumption",
    "may_2026_milestone_shape_only"
  ]
}
```

---

## MVP scope (Phase 3 — do not start until Phase 1 approved)

| # | Deliverable |
|---|-------------|
| 1 | Python package `relativity-ops-receipts` / CLI `relops` |
| 2 | `plan \| run \| doctor \| report` with `--json` |
| 3 | Profiles: `examples/stennis-ship.yaml`, `examples/powder-to-pad-compiler.yaml` |
| 4 | Bundled synthetic DAG (24+ nodes) — second-stage-ship scenario |
| 5 | Deterministic timeline simulator + critical-path slack |
| 6 | Optional `--compile-genome` for impossible-demo mode |
| 7 | `out/receipts/<run-id>/manifest.json`, `receipt.json`, `report.md` |
| 8 | **22+ pytest** on doctor rules + DAG validation + receipt schema |
| 9 | `examples/stennis-ship-receipt.json` committed |
| 10 | Static site: `enaguthi.com/relativity-ops-receipts/site/` — plan → doctor flags → receipt download |

### DO NOT

- Claim Relativity partnership or Terran R internal data
- Use proprietary print parameters, CAD, or ITAR-sensitive numbers
- PR decoy repos (`api-evangelist/relativity-space`, student forks)
- Build "Terran R as a website" with no CLI/tests
- Confuse with Relativity (e-discovery) or physics relativity repos

---

## Phase map

| Phase | Scope | Status |
|-------|-------|--------|
| **1** | `COMPANY_PROBLEM_CANVAS.md` + `TARGET_BRIEF_RELATIVITY_SPACE.md` + `EXECUTION_BOARD.md` | **This doc** |
| **2** | NO PR track | N/A |
| **3** | Product MVP → `github.com/Abhishek21g/relativity-ops-receipts` | Pending approval |
| **4** | Launch site + outreach | Pending |
| **5** | Outreach: careers / press — 3 sentences + demo | Pending |

---

## Outreach (draft — 3 sentences)

> Terrestrial Software's Factory Platform job posts describe multi-week manufacturing DAGs and durable workflow orchestration across print, test, and integration — I built an open Print-to-Launch Ops Receipts workbench (`plan/run/doctor/report`) that compiles a synthetic additive lifecycle into pass/fail receipts with critical-path slack. The demo models a May 2026-shaped second-stage ship scenario (design release → print cells → NDT → flight release → Stennis transport) and doctor-rules the coordination failures those workflows imply — queue overrun, release without NDT, revision drift. All synthetic, no proprietary data: https://enaguthi.com/relativity-ops-receipts/site/

### One-liner

> Print-to-Launch Ops Receipts — compile powder-to-pad factory lifecycle into auditable flight-release proof on a synthetic Terran-R DAG. https://enaguthi.com/relativity-ops-receipts/site/

---

## Open decisions (for user before Phase 3)

1. **Site hero:** Lead with `stenis-ship` (concrete May 2026 story) or `powder-to-pad-compiler` (max impossible)?
2. **Package import name:** `relativity_ops_receipts` vs shorter `relops`?
3. **Genome compiler in v0.1:** ship as `--compile-genome` stretch or require for MVP?
4. **Release-wave profile:** include `flight-part-wave.yaml` in v0.1 or Phase 3.1?

---

## Sources

- [relativityspace.com](https://www.relativityspace.com/) — mission, Terran R performance, team
- [May 2026 Company Update](https://www.relativityspace.com/press-release/2026/6/4/may-2026-company-updatenbspnbsp) — 1,455 parts, S2 ship, Stennis, LC-16
- [Stargate 4th Gen press release](https://www.relativityspace.com/press-release/2022/10/24/relativity-space-maps-path-to-terran-r-production-at-scale-with-unveil-of-stargate-4th-generation-metal-3d-printers) — software-defined manufacturing, Scott Van Vliet quote
- [Factory Platform — Software Engineer I](https://spacecrew.com/space-jobs/mblwz8gh-relativity-space-software-engineer-i-factory-platform) — MES, workflow engines, multi-week cycles
- [Senior Software Engineer Full Stack — YC](https://www.ycombinator.com/companies/relativity-space/jobs/iyaKG21-senior-software-engineer-full-stack) — Terrestrial Software mission
- [Lead Software Engineer Factory Platform — Built In](https://builtin.com/job/lead-software-engineer-factory-platform/10031484) — raw material → launch → Mars vision
- [ASSEMBLY Magazine — 3D printing extremes](https://www.assemblymag.com/articles/96935-relativity-space-takes-3d-printing-to-new-extremes) — 100× fewer parts, <60 days
- [Engineering.com — print complete rocket](https://www.engineering.com/relativity-space-steps-closer-to-3d-printing-complete-rocket-with-new-investment/) — Ellis on ERP + Mars
- [3DPrint.com — Stargate 4G horizontal](https://3dprint.com/295272/relativity-spaces-new-horizontal-stargate-3d-printer-featured-55x-build-volume/) — 120 ft build envelope (public)
