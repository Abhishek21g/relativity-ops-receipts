from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from relativity_ops_receipts.doctor import diagnose
from relativity_ops_receipts.models import Manifest, NodeSchedule, Profile, Receipt
from relativity_ops_receipts.planner import load_profile, topological_order


def simulate(profile: Profile, manifest: Manifest) -> Receipt:
    order = topological_order(profile.nodes)
    schedules: dict[str, NodeSchedule] = {}
    cell_free_at: dict[str, float] = {c["id"]: 0.0 for c in profile.print_cells}

    for node_id in order:
        node = profile.nodes[node_id]
        pred_ends = [schedules[p].scheduled_end_h for p in node.predecessors]
        earliest = max(pred_ends) if pred_ends else 0.0
        queue_wait = 0.0
        start = earliest

        if node.type == "print_job" and node.cell:
            queue_wait = max(0.0, cell_free_at[node.cell] - earliest)
            start = earliest + queue_wait
            cell_free_at[node.cell] = start + node.duration_h

        end = start + node.duration_h
        schedules[node_id] = NodeSchedule(
            node_id=node_id,
            node_type=node.type,
            earliest_start_h=earliest,
            scheduled_start_h=start,
            scheduled_end_h=end,
            queue_wait_h=queue_wait,
            slack_h=0.0,
        )

    _compute_slack(profile, schedules)
    critical_path = _critical_path(profile, schedules)
    for node_id in critical_path:
        schedules[node_id].on_critical_path = True

    transport_end = _transport_end(schedules)
    window = profile.transport_window
    makes_window = True
    if window and transport_end is not None:
        makes_window = transport_end <= float(window.get("latest_depart_h", 1e9))

    min_slack = min((s.slack_h for s in schedules.values()), default=0.0)
    genome_chain = _build_genome_chain(profile, manifest.compile_genome)

    receipt = Receipt(
        run_id=manifest.run_id,
        profile_id=profile.profile_id,
        generated_at=datetime.now(timezone.utc).isoformat(),
        labels=profile.labels,
        constraints={"total": 0, "passed": 0, "failed": 0, "warned": 0},
        doctor_findings=[],
        timeline_summary={
            "t0_h": 0,
            "critical_path": critical_path,
            "critical_path_slack_h": min_slack,
            "makes_transport_window": makes_window,
            "transport_end_h": transport_end,
            "total_duration_h": max((s.scheduled_end_h for s in schedules.values()), default=0.0),
            "max_queue_wait_h": max((s.queue_wait_h for s in schedules.values()), default=0.0),
        },
        schedule=list(schedules.values()),
        genome_chain=genome_chain,
        assumptions=manifest.assumptions,
        profile=profile.to_dict(),
    )
    receipt._profile_obj = profile  # type: ignore[attr-defined]
    receipt.doctor_findings = diagnose(receipt)
    _tally_constraints(receipt)
    return receipt


def run_from_manifest(manifest_path: Path, compile_genome: bool = False) -> Receipt:
    manifest_data = json.loads(manifest_path.read_text())
    profile_path = Path(manifest_data["profile_path"])
    profile = load_profile(profile_path)
    manifest = Manifest(
        run_id=manifest_data["run_id"],
        profile_id=manifest_data["profile_id"],
        profile_path=str(profile_path),
        scenario=manifest_data.get("scenario", ""),
        labels=manifest_data.get("labels", []),
        node_count=manifest_data.get("node_count", len(profile.nodes)),
        compile_genome=compile_genome or manifest_data.get("compile_genome", False),
        assumptions=manifest_data.get("assumptions", []),
    )
    return simulate(profile, manifest)


def write_receipt(receipt: Receipt, out_dir: Path) -> Path:
    receipt_dir = out_dir / "receipts" / receipt.run_id
    receipt_dir.mkdir(parents=True, exist_ok=True)
    receipt_path = receipt_dir / "receipt.json"
    receipt_path.write_text(json.dumps(receipt.to_dict(), indent=2) + "\n")
    latest = out_dir / "receipt.json"
    latest.write_text(json.dumps(receipt.to_dict(), indent=2) + "\n")
    return receipt_path


def _successors(profile: Profile, node_id: str) -> list[str]:
    return [n.id for n in profile.nodes.values() if node_id in n.predecessors]


def _compute_slack(profile: Profile, schedules: dict[str, NodeSchedule]) -> None:
    if not schedules:
        return
    project_end = max(s.scheduled_end_h for s in schedules.values())

    latest_start: dict[str, float] = {}
    for node_id in reversed(topological_order(profile.nodes)):
        node = profile.nodes[node_id]
        succs = _successors(profile, node_id)
        if not succs:
            latest_start[node_id] = project_end - node.duration_h
        else:
            latest_start[node_id] = min(latest_start[s] for s in succs) - node.duration_h
        schedules[node_id].slack_h = latest_start[node_id] - schedules[node_id].scheduled_start_h


def _critical_path(profile: Profile, schedules: dict[str, NodeSchedule]) -> list[str]:
    if not schedules:
        return []
    terminal = next(
        (nid for nid in schedules if "STENNIS" in nid and schedules[nid].node_type == "transport"),
        None,
    )
    if terminal is None:
        end_node = max(schedules.values(), key=lambda s: s.scheduled_end_h).node_id
    else:
        end_node = terminal
    path = [end_node]
    current = end_node
    while True:
        sched = schedules[current]
        preds = profile.nodes[current].predecessors
        if not preds:
            break
        best = None
        best_end = -1.0
        for pid in preds:
            ps = schedules[pid]
            if ps.scheduled_end_h <= sched.scheduled_start_h + 1e-6 and ps.scheduled_end_h >= best_end:
                best = pid
                best_end = ps.scheduled_end_h
        if best is None:
            break
        path.insert(0, best)
        current = best
    return path


def _transport_end(schedules: dict[str, NodeSchedule]) -> float | None:
    for sched in schedules.values():
        if sched.node_type == "transport" and "STENNIS" in sched.node_id:
            return sched.scheduled_end_h
    transport_nodes = [s for s in schedules.values() if s.node_type == "transport"]
    if transport_nodes:
        return max(s.scheduled_end_h for s in transport_nodes)
    return None


def _build_genome_chain(profile: Profile, enabled: bool) -> dict:
    if not enabled:
        return {"enabled": False, "parts_attested": 0, "chain_intact": None, "records": []}
    attested = 0
    broken = False
    records_by_id: dict[str, dict[str, str]] = {}
    print_jobs = [n for n in profile.nodes.values() if n.type == "print_job"]
    for node in print_jobs:
        if not node.powder_lot:
            broken = True
            continue
        if node.genome_parent:
            parent = profile.nodes.get(node.genome_parent)
            if parent is None or not parent.powder_lot:
                broken = True
        payload = f"{node.id}:{node.powder_lot}:{node.design_rev}:{node.genome_parent or ''}"
        digest = hashlib.sha256(payload.encode()).hexdigest()[:16]
        records_by_id[node.id] = {"part_id": node.id, "genome_hash": digest, "parent": node.genome_parent or ""}
        attested += 1
    if print_jobs and attested < len(print_jobs):
        broken = True
    return {
        "enabled": True,
        "parts_attested": attested,
        "chain_intact": not broken and attested > 0,
        "records": list(records_by_id.values()),
    }


def _tally_constraints(receipt: Receipt) -> None:
    failed = sum(1 for f in receipt.doctor_findings if f.severity == "FAIL")
    warned = sum(1 for f in receipt.doctor_findings if f.severity == "WARN")
    total = len(receipt.doctor_findings)
    receipt.constraints = {
        "total": total,
        "passed": max(0, total - failed - warned),
        "failed": failed,
        "warned": warned,
    }
