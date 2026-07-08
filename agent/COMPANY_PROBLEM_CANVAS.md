# Relativity Space — Problem Canvas

## 1. What is the company solving? (mission, in one sentence)

Relativity Space is building **reusable launch (Terran R)** through vertically integrated **software-defined additive manufacturing** — 3D-printed rocket structures, factory automation, and the Terrestrial Software stack that connects raw material → build → test → launch.

## 2. Who is the customer / user?

| Segment | User | What they need |
|---------|------|----------------|
| **Launch customers** | Commercial/gov satellite operators | Reliable, routine access to LEO/GTO on Terran R |
| **Factory operators** | Technicians, manufacturing engineers, print-cell leads | Work orders, real-time process monitoring, intervention tools |
| **Design / release** | Structures, propulsion, avionics engineers | Flight-part release gates, revision control, downstream unlock |
| **Integration / logistics** | Stage integration, quality, operations | Multi-week DAG coordination: NDT → mate → transport windows |
| **Test & launch** | Stennis test ops, LC-16 pad teams | Ground systems, stand readiness, vehicle checkout receipts |
| **Terrestrial Software** | Factory Platform squad (~8 eng / ~40 org) | MES, planning engines, durable workflow orchestration, data platform |
| **Our artifact audience** | Factory Platform / Terrestrial Software hiring managers — people evaluating whether we understand **additive manufacturing ops at rocket scale**, not generic space dashboards |

## 3. What pain do they publicly describe?

> "Terrestrial Software is the central nervous system of Relativity Space, powering design, manufacturing, testing, and launch through a unified stack of enterprise applications, factory automation, and ground systems. This team enables instant data accessibility and automated decision-making embedded in every workflow, removing friction and accelerating intelligent, company-wide operations." — [Senior Software Engineer, Full Stack (YC job board)](https://www.ycombinator.com/companies/relativity-space/jobs/iyaKG21-senior-software-engineer-full-stack)

> "You'll build our entire in-house ERP stack from scratch — manufacturing execution systems (MES), production planning engines, and durable workflow orchestration that runs our factory autonomously. The core challenge is automating complex manufacturing processes that span weeks while handling failures gracefully." — [Software Engineer I — Factory Platform](https://spacecrew.com/space-jobs/mblwz8gh-relativity-space-software-engineer-i-factory-platform)

> "Design workflow engines that coordinate hundreds of interdependent manufacturing steps. Build state machines that handle multi-week production cycles with automatic retry logic, human escalation, and rollback capabilities." — same posting

> "Being a software-driven manufacturing company allows us to achieve unique product features, such as integrated pad-ups and domes, with radical flexibility." — Scott Van Vliet, SVP Software Engineering, [Stargate 4th Gen press release](https://www.relativityspace.com/press-release/2022/10/24/relativity-space-maps-path-to-terran-r-production-at-scale-with-unveil-of-stargate-4th-generation-metal-3d-printers)

> "Incorporating AI-driven controls, [our] printers continuously optimize production, resulting in exponentially compounded quality and time improvements… Disrupting 60 years of aerospace, [we] offer a radically simplified supply chain, building a rocket with 100 times fewer parts in less than 60 days." — Tim Ellis, [ASSEMBLY Magazine](https://www.assemblymag.com/articles/96935-relativity-space-takes-3d-printing-to-new-extremes)

> "This month, 1,455 flight parts were released, supporting continued progress toward first stage integration… Teams finalized second stage integration… the stage left the factory and transited to the Port of Long Beach… loaded onto a sea vessel and began its journey to NASA Stennis." — [May 2026 Company Update](https://www.relativityspace.com/press-release/2026/6/4/may-2026-company-updatenbspnbsp)

> "Long term, Relativity's core mission is to create an entirely new process for building and flying rockets, so everything from materials to the supply chain and factory [enterprise resource planning] software and how you design and build rockets." — Tim Ellis, [Engineering.com](https://www.engineering.com/relativity-space-steps-closer-to-3d-printing-complete-rocket-with-new-investment/)

## 4. What gap exists today?

| Gap | Why it matters | Evidence |
|-----|----------------|----------|
| **Weeks-long manufacturing DAGs** | Print → NDT → flight release → integration → transport must stay coherent across hundreds of steps; one missed gate blocks stage ship | Factory Platform job: "hundreds of interdependent manufacturing steps," multi-week cycles |
| **Flight-part release waves** | 1,455 parts released in one month must unlock downstream integration without revision drift or out-of-order harness/avionics release | May 2026 update: design release volume + first-stage integration unlock |
| **Print-cell scheduling under physical constraints** | Stargate cells, alloy/process profiles, and material intake compete for the same factory floor | Stargate 4G horizontal printers; software-defined manufacturing thesis |
| **As-built vs as-designed for additive** | In-process monitoring promises tight tolerances; flight release still needs auditable attestation chain | AI-driven controls + in-process monitoring (public); no OSS "receipt compiler" |
| **Stage transport as hard deadline** | Second-stage ship to Stennis is a coordination milestone across build, quality, logistics, test stand readiness | May 2026: Long Beach → port → sea → Stennis |
| **No public receipt discipline for factory lifecycle** | Terrestrial Software sells internal MES/workflow; external candidates can't demonstrate they grasp the ops problem | Gap we fill (inferred from job posts + gold standard) |

### The big problem (executive frame)

Relativity's bet is not "we 3D-print parts." It is **software-defined manufacturing at vehicle scale**: fewer parts, faster iteration, factory automation from powder to pad — with the long-term vision of printing on Mars.

The bottleneck is not Stargate hardware. It is **proving that a fully additive, high-rate factory can release flight hardware faster than traditional aerospace without losing the audit trail**:

- When 1,455 flight parts drop in one month, what is the critical path to first-stage integration?
- Can a printed thrust structure ship to test before NDT sign-off on a dependent feedline?
- Does the as-built revision still match the flight-release revision when the stage leaves Long Beach?

No public tooling demonstrates that **print-to-launch receipt discipline**. That is the wedge.

## 5. Our product thesis (one sentence)

**We built Print-to-Launch Ops Receipts so that factory and integration planners can compile a synthetic additive-manufacturing lifecycle (design → print → NDT → flight release → mate → stage ship) into pass/fail receipts with critical-path slack — without proprietary Stargate telemetry, CAD, or ITAR data.**

### Product name

**Print-to-Launch Ops Receipts** (`relativity-ops-receipts`)

CLI: `relops plan | run | doctor | report`

### The "impossible idea" (strategic, labeled synthetic)

**Powder-to-Pad Flight Release Compiler** — Relativity's publicly stated goal is to print *entire rockets* autonomously, on Earth and eventually Mars, with ERP software as core IP. The "impossible" question their Terrestrial Software team must answer daily:

> *Can you compile thousands of interdependent additive builds into one auditable flight-release proof before a stage hits the dock?*

Traditional aerospace proves airworthiness with part counts, tooling, and years of paper trail. Relativity claims **100× fewer parts in <60 days** via software-defined printing. That only works if the **digital thread** from powder lot → print cell → process genome → NDT → flight release → integration milestone stays **compilable and doctorable** at factory rate.

Our demo does not print metal. It **compiles a synthetic Terran-R-style part graph** (second-stage-ship scenario, May 2026-shaped milestones) and runs doctor rules that catch the coordination failures Factory Platform engineers describe: queue overrun, release without NDT, transport window miss, harness/avionics ordering violations, sim-vs-as-built revision drift.

We do **not** claim partnership, Terran R internal data, or Stargate process parameters. All numbers labeled `ASSUMPTION` in receipt JSON.

### Why this is bigger than a generic rocket dashboard

| Generic dashboard | Our artifact |
|-------------------|--------------|
| Vehicle spec page (LEO kg, engine count) | **Lifecycle DAG**: print cells → gates → integration → ship |
| Gantt chart screenshot | Simulated timeline with critical-path slack in hours/days |
| "Factory of the future" marketing | **Doctor**: flight release without NDT, print queue overrun, revision drift |
| Needs factory VPN | Bundled `stenis-ship` synthetic scenario, runs in 60s |
| Terran R website clone | Receipt JSON: milestone pass/fail + assumption log |

## 6. Why this is NOT the PR

| Track | Status | Fixes | Proves |
|-------|--------|-------|--------|
| **PR** | **NONE** — [RelativitySpace](https://github.com/RelativitySpace) has **0 public repos**; do not PR decoy forks (`api-evangelist/relativity-space`, student `terran1-sim` forks) | — | — |
| **Product (Print-to-Launch Ops Receipts)** | Phase 1 | — | Understands Terrestrial Software's mission: factory automation, multi-week workflow orchestration, flight-release coordination at additive-manufacturing rate |

**Not Relativity (e-discovery). Not physics "relativity" repos.**

## 7. Mock/demo scenario

A hiring manager runs this in ~60 seconds:

```bash
pip install -e .
relops plan --profile examples/stennis-ship.yaml
relops run  --manifest .relops/manifest.json
relops doctor --receipt .relops/receipt.json
relops report --receipt .relops/receipt.json --json > examples/stennis-ship-receipt.json
```

**What they see:**

1. **plan** — Build manifest: ~40 synthetic flight parts (subset of the 1,455/month order-of-magnitude story), 3 print cells, alloy/process profiles, NDT gates, second-stage integration milestones, sea-transport window to Stennis
2. **run** — Deterministic lifecycle timeline: design release → print queue → NDT → flight release → mate → factory checkout → port load
3. **doctor** — Flags `FLIGHT_RELEASE_WITHOUT_NDT`, `PRINT_QUEUE_OVERRUN`, `STAGE_TRANSPORT_WINDOW_MISS`, `HARNESS_RELEASE_OUT_OF_ORDER`, `AS_BUILT_REVISION_DRIFT`
4. **report** — Receipt JSON: `constraints_passed: 12/17`, `critical_path_slack_h: -18` (miss), `assumptions: ["synthetic_dag", "public_order_of_magnitude"]`

**Stretch demo (the "impossible compiler" one-liner on the site):**

```bash
relops plan --profile examples/powder-to-pad-compiler.yaml
relops run  --manifest .relops/manifest.json --compile-genome
relops doctor --receipt .relops/receipt.json --strict
```

Shows **print-genome chain attestation** across the full synthetic DAG — the auditable digital thread Relativity's public story implies but no OSS tool demonstrates.
