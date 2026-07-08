from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from relativity_ops_receipts.models import Finding, Node, Profile, Receipt


SEVERITY_ORDER = {"FAIL": 0, "WARN": 1, "INFO": 2}


def load_receipt(path: Path) -> Receipt:
    data = json.loads(path.read_text())
    return receipt_from_dict(data)


def receipt_from_dict(data: dict[str, Any]) -> Receipt:
    from relativity_ops_receipts.models import NodeSchedule

    profile_data = data.get("profile", {})
    nodes: dict[str, Node] = {}
    for raw in profile_data.get("nodes", {}).values():
        nodes[raw["id"]] = Node(
            id=raw["id"],
            type=raw["type"],
            duration_h=float(raw["duration_h"]),
            predecessors=list(raw.get("predecessors", [])),
            cell=raw.get("cell"),
            alloy_profile=raw.get("alloy_profile"),
            design_rev=raw.get("design_rev"),
            as_built_rev=raw.get("as_built_rev"),
            sim_rev=raw.get("sim_rev"),
            signoff=list(raw.get("signoff", [])) or None,
            method=raw.get("method"),
            retry_policy=raw.get("retry_policy"),
            failed=bool(raw.get("failed", False)),
            signoffs_satisfied=list(raw.get("signoffs_satisfied", [])),
            powder_lot=raw.get("powder_lot"),
            genome_parent=raw.get("genome_parent"),
        )
    profile = Profile(
        profile_id=profile_data.get("profile_id", data.get("profile_id", "")),
        scenario=profile_data.get("scenario", ""),
        labels=list(profile_data.get("labels", [])),
        nodes=nodes,
        transport_window=dict(profile_data.get("transport_window", {})),
        release_wave=dict(profile_data.get("release_wave", {})),
        print_cells=list(profile_data.get("print_cells", [])),
        alloy_profiles=list(profile_data.get("alloy_profiles", [])),
        constraints=dict(profile_data.get("constraints", {})),
    ) if nodes else None

    schedule = [
        NodeSchedule(**s) for s in data.get("schedule", [])
    ]
    findings = [Finding(**f) for f in data.get("doctor_findings", [])]

    receipt = Receipt(
        run_id=data["run_id"],
        profile_id=data["profile_id"],
        generated_at=data.get("generated_at", ""),
        labels=list(data.get("labels", [])),
        constraints=dict(data.get("constraints", {})),
        doctor_findings=findings,
        timeline_summary=dict(data.get("timeline_summary", {})),
        schedule=schedule,
        genome_chain=dict(data.get("genome_chain", {})),
        assumptions=list(data.get("assumptions", [])),
        profile=profile_data,
    )
    receipt._profile_obj = profile  # type: ignore[attr-defined]
    return receipt


def diagnose(receipt: Receipt) -> list[Finding]:
    profile = getattr(receipt, "_profile_obj", None)
    if profile is None and receipt.profile:
        profile = _profile_from_receipt(receipt)
    if profile is None:
        return [
            Finding(
                "PROFILE_MISSING",
                "FAIL",
                "Receipt missing embedded profile — cannot run doctor rules.",
            )
        ]

    findings: list[Finding] = []
    schedule_by_id = {s.node_id: s for s in receipt.schedule}

    findings.extend(_check_flight_release_without_ndt(profile, schedule_by_id))
    findings.extend(_check_ndt_without_print(profile, schedule_by_id))
    findings.extend(_check_print_queue_overrun(profile, receipt))
    findings.extend(_check_print_cell_double_book(profile, schedule_by_id))
    findings.extend(_check_as_built_revision_drift(profile))
    findings.extend(_check_sim_vs_release_revision_drift(profile))
    findings.extend(_check_harness_release_out_of_order(profile, schedule_by_id))
    findings.extend(_check_fluids_before_structure(profile, schedule_by_id))
    findings.extend(_check_integration_before_flight_release(profile, schedule_by_id))
    findings.extend(_check_stage_transport_window_miss(profile, receipt))
    findings.extend(_check_factory_checkout_incomplete(profile, schedule_by_id))
    findings.extend(_check_transport_before_port(profile, schedule_by_id))
    findings.extend(_check_missing_print_genome(profile, receipt))
    findings.extend(_check_genome_chain_broken(receipt))
    findings.extend(_check_alloy_process_mismatch(profile))
    findings.extend(_check_release_wave_backlog(profile, receipt))
    findings.extend(_check_critical_path_negative_slack(receipt))
    findings.extend(_check_gate_signoff_missing(profile))
    findings.extend(_check_rollback_without_retry(profile))
    findings.extend(_check_test_stand_not_ready(profile, schedule_by_id))
    findings.extend(_check_assumption_stale(profile))
    findings.extend(_check_itar_sensitive_field(receipt))

    findings.sort(key=lambda f: SEVERITY_ORDER.get(f.severity, 9))
    return findings


def _profile_from_receipt(receipt: Receipt) -> Profile | None:
    data = receipt.profile
    if not data.get("nodes"):
        return None
    nodes = {}
    for raw in data["nodes"].values():
        nodes[raw["id"]] = Node(
            id=raw["id"],
            type=raw["type"],
            duration_h=float(raw["duration_h"]),
            predecessors=list(raw.get("predecessors", [])),
            cell=raw.get("cell"),
            alloy_profile=raw.get("alloy_profile"),
            design_rev=raw.get("design_rev"),
            as_built_rev=raw.get("as_built_rev"),
            sim_rev=raw.get("sim_rev"),
            signoff=list(raw.get("signoff", [])) or None,
            method=raw.get("method"),
            retry_policy=raw.get("retry_policy"),
            failed=bool(raw.get("failed", False)),
            signoffs_satisfied=list(raw.get("signoffs_satisfied", [])),
            powder_lot=raw.get("powder_lot"),
            genome_parent=raw.get("genome_parent"),
        )
    return Profile(
        profile_id=data.get("profile_id", receipt.profile_id),
        scenario=data.get("scenario", ""),
        labels=list(data.get("labels", [])),
        nodes=nodes,
        transport_window=dict(data.get("transport_window", {})),
        release_wave=dict(data.get("release_wave", {})),
        print_cells=list(data.get("print_cells", [])),
        alloy_profiles=list(data.get("alloy_profiles", [])),
        constraints=dict(data.get("constraints", {})),
    )


def _lineage_part_id(node_id: str) -> str:
    for prefix in ("FR-", "NDT-", "PJ-"):
        if node_id.startswith(prefix):
            return node_id[len(prefix):]
    return node_id


def _matching_ndt(fr_id: str, profile: Profile) -> str | None:
    suffix = _lineage_part_id(fr_id)
    for nid, node in profile.nodes.items():
        if node.type == "ndt_gate" and suffix in nid:
            return nid
    return None


def _matching_print(fr_id: str, profile: Profile) -> str | None:
    suffix = _lineage_part_id(fr_id)
    for nid, node in profile.nodes.items():
        if node.type == "print_job" and suffix in nid:
            return nid
    return None


def _check_flight_release_without_ndt(profile: Profile, schedule: dict) -> list[Finding]:
    findings = []
    for nid, node in profile.nodes.items():
        if node.type != "flight_release":
            continue
        ndt_id = _matching_ndt(nid, profile)
        if not ndt_id:
            continue
        fr_sched = schedule.get(nid)
        ndt_sched = schedule.get(ndt_id)
        if fr_sched and ndt_sched and fr_sched.scheduled_start_h < ndt_sched.scheduled_end_h:
            findings.append(
                Finding(
                    "FLIGHT_RELEASE_WITHOUT_NDT",
                    "FAIL",
                    f"Flight release {nid} starts before NDT {ndt_id} completes.",
                    node_id=nid,
                    observed=fr_sched.scheduled_start_h,
                    threshold=ndt_sched.scheduled_end_h,
                )
            )
    return findings


def _check_ndt_without_print(profile: Profile, schedule: dict) -> list[Finding]:
    findings = []
    for nid, node in profile.nodes.items():
        if node.type != "ndt_gate":
            continue
        pj_id = _matching_print(nid.replace("NDT-", "FR-"), profile) or _matching_print(nid, profile)
        if not pj_id:
            for pid, pnode in profile.nodes.items():
                if pnode.type == "print_job" and _lineage_part_id(nid) in pid:
                    pj_id = pid
                    break
        if not pj_id:
            continue
        ndt_sched = schedule.get(nid)
        pj_sched = schedule.get(pj_id)
        if ndt_sched and pj_sched and ndt_sched.scheduled_start_h < pj_sched.scheduled_end_h:
            findings.append(
                Finding(
                    "NDT_WITHOUT_PRINT_COMPLETE",
                    "FAIL",
                    f"NDT {nid} starts before print job {pj_id} completes.",
                    node_id=nid,
                )
            )
    return findings


def _check_print_queue_overrun(profile: Profile, receipt: Receipt) -> list[Finding]:
    max_wait = float(profile.constraints.get("max_queue_wait_h", 72))
    findings = []
    for sched in receipt.schedule:
        if sched.queue_wait_h > max_wait:
            findings.append(
                Finding(
                    "PRINT_QUEUE_OVERRUN",
                    "FAIL" if sched.queue_wait_h > max_wait * 1.5 else "WARN",
                    f"Print queue wait {sched.queue_wait_h:.1f}h exceeds max {max_wait}h.",
                    node_id=sched.node_id,
                    observed=sched.queue_wait_h,
                    threshold=max_wait,
                )
            )
    return findings


def _check_print_cell_double_book(profile: Profile, schedule: dict) -> list[Finding]:
    findings = []
    by_cell: dict[str, list] = {}
    for nid, node in profile.nodes.items():
        if node.type == "print_job" and node.cell:
            by_cell.setdefault(node.cell, []).append(schedule[nid])
    for cell, jobs in by_cell.items():
        sorted_jobs = sorted(jobs, key=lambda s: s.scheduled_start_h)
        for i in range(len(sorted_jobs) - 1):
            if sorted_jobs[i].scheduled_end_h > sorted_jobs[i + 1].scheduled_start_h + 1e-6:
                findings.append(
                    Finding(
                        "PRINT_CELL_DOUBLE_BOOK",
                        "FAIL",
                        f"Overlapping print jobs on cell {cell}.",
                        node_id=sorted_jobs[i + 1].node_id,
                    )
                )
    return findings


def _check_as_built_revision_drift(profile: Profile) -> list[Finding]:
    findings = []
    for nid, node in profile.nodes.items():
        if node.design_rev and node.as_built_rev and node.design_rev != node.as_built_rev:
            if node.type in ("flight_release", "integration", "print_job"):
                findings.append(
                    Finding(
                        "AS_BUILT_REVISION_DRIFT",
                        "FAIL",
                        f"As-built rev {node.as_built_rev} != design rev {node.design_rev} on {nid}.",
                        node_id=nid,
                    )
                )
    return findings


def _check_sim_vs_release_revision_drift(profile: Profile) -> list[Finding]:
    findings = []
    strict = profile.constraints.get("twin_tolerance_rev") == "exact"
    for nid, node in profile.nodes.items():
        if node.sim_rev and node.design_rev and node.sim_rev != node.design_rev:
            findings.append(
                Finding(
                    "SIM_VS_RELEASE_REVISION_DRIFT",
                    "FAIL" if strict else "WARN",
                    f"Sim rev {node.sim_rev} != design rev {node.design_rev} on {nid}.",
                    node_id=nid,
                )
            )
    return findings


def _check_harness_release_out_of_order(profile: Profile, schedule: dict) -> list[Finding]:
    findings = []
    avionics_dr = next((n for n in profile.nodes if "AVIONICS" in n and profile.nodes[n].type == "design_release"), None)
    avionics_int = next((n for n in profile.nodes if profile.nodes[n].type == "integration" and "AVIONICS" in n), None)
    if avionics_dr and avionics_int:
        dr_s = schedule.get(avionics_dr)
        int_s = schedule.get(avionics_int)
        if dr_s and int_s and int_s.scheduled_start_h < dr_s.scheduled_end_h:
            findings.append(
                Finding(
                    "HARNESS_RELEASE_OUT_OF_ORDER",
                    "FAIL",
                    "Avionics integration starts before avionics design release completes.",
                    node_id=avionics_int,
                )
            )
    return findings


def _check_fluids_before_structure(profile: Profile, schedule: dict) -> list[Finding]:
    structure = next((n for n in profile.nodes if "THRUST-STRUCTURE" in n or n == "INT-THRUST-STRUCTURE"), None)
    fluids = next((n for n in profile.nodes if profile.nodes[n].type == "integration" and "FLUIDS" in n), None)
    if not structure or not fluids:
        return []
    s_sched = schedule.get(structure)
    f_sched = schedule.get(fluids)
    if s_sched and f_sched and f_sched.scheduled_start_h < s_sched.scheduled_end_h:
        return [
            Finding(
                "FLUIDS_BEFORE_STRUCTURE",
                "FAIL",
                "Fluids integration starts before thrust structure mate completes.",
                node_id=fluids,
            )
        ]
    return []


def _check_integration_before_flight_release(profile: Profile, schedule: dict) -> list[Finding]:
    findings = []
    for nid, node in profile.nodes.items():
        if node.type != "integration":
            continue
        for fr_id, fr_node in profile.nodes.items():
            if fr_node.type != "flight_release":
                continue
            if _lineage_part_id(fr_id) in nid or _lineage_part_id(fr_id) in nid.replace("INT-", ""):
                fr_sched = schedule.get(fr_id)
                int_sched = schedule.get(nid)
                if fr_sched and int_sched and int_sched.scheduled_start_h < fr_sched.scheduled_end_h:
                    findings.append(
                        Finding(
                            "INTEGRATION_BEFORE_FLIGHT_RELEASE",
                            "FAIL",
                            f"Integration {nid} starts before flight release {fr_id}.",
                            node_id=nid,
                        )
                    )
    return findings


def _check_stage_transport_window_miss(profile: Profile, receipt: Receipt) -> list[Finding]:
    window = profile.transport_window
    if not window:
        return []
    transport_end = receipt.timeline_summary.get("transport_end_h")
    latest = float(window.get("latest_depart_h", 1e9))
    if transport_end is not None and transport_end > latest:
        return [
            Finding(
                "STAGE_TRANSPORT_WINDOW_MISS",
                "FAIL",
                f"Sea transport ends at {transport_end:.1f}h after latest window {latest:.1f}h.",
                node_id="TRN-SEA-STENNIS",
                observed=transport_end,
                threshold=latest,
            )
        ]
    return []


def _check_factory_checkout_incomplete(profile: Profile, schedule: dict) -> list[Finding]:
    findings = []
    chk = next((n for n in profile.nodes if profile.nodes[n].type == "checkout"), None)
    if not chk:
        return []
    chk_sched = schedule.get(chk)
    for nid, node in profile.nodes.items():
        if node.type == "transport":
            trn = schedule.get(nid)
            if chk_sched and trn and trn.scheduled_start_h < chk_sched.scheduled_end_h:
                findings.append(
                    Finding(
                        "FACTORY_CHECKOUT_INCOMPLETE",
                        "FAIL",
                        f"Transport {nid} starts before factory checkout completes.",
                        node_id=nid,
                    )
                )
    return findings


def _check_transport_before_port(profile: Profile, schedule: dict) -> list[Finding]:
    port = next((n for n in profile.nodes if "PORT" in n), None)
    sea = next((n for n in profile.nodes if "SEA" in n or "STENNIS" in n), None)
    if not port or not sea:
        return []
    port_s = schedule.get(port)
    sea_s = schedule.get(sea)
    if port_s and sea_s and sea_s.scheduled_start_h < port_s.scheduled_end_h:
        return [
            Finding(
                "TRANSPORT_BEFORE_PORT_STAGING",
                "FAIL",
                "Sea leg starts before port staging completes.",
                node_id=sea,
            )
        ]
    return []


def _check_missing_print_genome(profile: Profile, receipt: Receipt) -> list[Finding]:
    if not profile.constraints.get("require_genome_chain") and not receipt.genome_chain.get("enabled"):
        return []
    findings = []
    for nid, node in profile.nodes.items():
        if node.type == "print_job" and not node.powder_lot:
            findings.append(
                Finding(
                    "MISSING_PRINT_GENOME",
                    "FAIL",
                    f"Print job {nid} missing powder lot / genome attestation.",
                    node_id=nid,
                )
            )
    return findings


def _check_genome_chain_broken(receipt: Receipt) -> list[Finding]:
    chain = receipt.genome_chain
    if not chain.get("enabled"):
        return []
    if chain.get("chain_intact") is False:
        return [
            Finding(
                "GENOME_CHAIN_BROKEN",
                "FAIL",
                "Print genome parent attestation chain is broken.",
            )
        ]
    return []


def _check_alloy_process_mismatch(profile: Profile) -> list[Finding]:
    valid = {a["id"] for a in profile.alloy_profiles}
    findings = []
    for nid, node in profile.nodes.items():
        if node.alloy_profile and node.alloy_profile not in valid:
            findings.append(
                Finding(
                    "ALLOY_PROCESS_MISMATCH",
                    "WARN",
                    f"Unknown alloy profile {node.alloy_profile} on {nid}.",
                    node_id=nid,
                )
            )
    return findings


def _check_release_wave_backlog(profile: Profile, receipt: Receipt) -> list[Finding]:
    wave = profile.release_wave
    if not wave:
        return []
    max_backlog = float(wave.get("max_wave_backlog", 12))
    depth = receipt.timeline_summary.get("max_queue_wait_h", 0) / 6.0
    if depth > max_backlog:
        return [
            Finding(
                "RELEASE_WAVE_BACKLOG",
                "WARN",
                f"Synthetic release-wave queue pressure {depth:.1f} exceeds max {max_backlog}.",
                observed=depth,
                threshold=max_backlog,
            )
        ]
    return []


def _check_critical_path_negative_slack(receipt: Receipt) -> list[Finding]:
    slack = receipt.timeline_summary.get("critical_path_slack_h", 0)
    if slack < -1e-6:
        return [
            Finding(
                "CRITICAL_PATH_NEGATIVE_SLACK",
                "FAIL",
                f"Critical path slack is negative ({slack:.1f}h) — schedule infeasible.",
                observed=slack,
            )
        ]
    return []


def _check_gate_signoff_missing(profile: Profile) -> list[Finding]:
    findings = []
    for nid, node in profile.nodes.items():
        if not node.signoff:
            continue
        missing = [r for r in node.signoff if r not in node.signoffs_satisfied]
        if missing:
            findings.append(
                Finding(
                    "GATE_SIGNOFF_MISSING",
                    "FAIL",
                    f"Node {nid} missing signoffs: {', '.join(missing)}.",
                    node_id=nid,
                )
            )
    return findings


def _check_rollback_without_retry(profile: Profile) -> list[Finding]:
    findings = []
    for nid, node in profile.nodes.items():
        if node.failed and not node.retry_policy:
            findings.append(
                Finding(
                    "ROLLBACK_WITHOUT_RETRY_PLAN",
                    "WARN",
                    f"Failed node {nid} has no retry_policy defined.",
                    node_id=nid,
                )
            )
    return findings


def _check_test_stand_not_ready(profile: Profile, schedule: dict) -> list[Finding]:
    tsp = next((n for n in profile.nodes if profile.nodes[n].type == "test_stand_prep"), None)
    trn = next((n for n in profile.nodes if "STENNIS" in n), None)
    if not tsp or not trn:
        return []
    tsp_s = schedule.get(tsp)
    trn_s = schedule.get(trn)
    if tsp_s and trn_s and trn_s.scheduled_end_h < tsp_s.scheduled_end_h:
        return [
            Finding(
                "TEST_STAND_NOT_READY",
                "WARN",
                "Stage arrives at Stennis before test stand prep completes.",
                node_id=trn,
            )
        ]
    return []


def _check_assumption_stale(profile: Profile) -> list[Finding]:
    expiry = profile.constraints.get("assumption_expiry")
    if not expiry:
        return []
    return [
        Finding(
            "ASSUMPTION_STALE",
            "INFO",
            f"Profile assumption expiry {expiry} — refresh public order-of-magnitude bands.",
        )
    ]


def _check_itar_sensitive_field(receipt: Receipt) -> list[Finding]:
  # block obviously sensitive patterns in raw receipt JSON
    raw = json.dumps(receipt.to_dict())
    patterns = [
        r"\bITAR\b",
        r"export[-_]?controlled",
        r"proprietary[-_]?cad",
    ]
    for pat in patterns:
        if re.search(pat, raw, re.IGNORECASE):
            return [
                Finding(
                    "ITAR_SENSITIVE_FIELD",
                    "FAIL",
                    f"Receipt contains blocked pattern: {pat}",
                )
            ]
    return []
