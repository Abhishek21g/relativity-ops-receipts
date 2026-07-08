from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import yaml

from relativity_ops_receipts.models import Manifest, Node, Profile


def load_profile(path: Path) -> Profile:
    data = yaml.safe_load(path.read_text())
    nodes: dict[str, Node] = {}
    for raw in data.get("nodes", []):
        node = Node(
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
        nodes[node.id] = node
    _validate_dag(nodes)
    return Profile(
        profile_id=data["profile_id"],
        scenario=data.get("scenario", ""),
        labels=list(data.get("labels", [])),
        nodes=nodes,
        transport_window=dict(data.get("transport_window", {})),
        release_wave=dict(data.get("release_wave", {})),
        print_cells=list(data.get("print_cells", [])),
        alloy_profiles=list(data.get("alloy_profiles", [])),
        constraints=dict(data.get("constraints", {})),
    )


def build_manifest(profile_path: Path, compile_genome: bool = False) -> Manifest:
    profile = load_profile(profile_path)
    assumptions = [
        "synthetic_part_graph",
        "duration_bands_assumption",
        "public_order_of_magnitude_only",
    ]
    if profile.scenario:
        assumptions.append(f"scenario:{profile.scenario}")
    return Manifest(
        run_id=str(uuid.uuid4()),
        profile_id=profile.profile_id,
        profile_path=str(profile_path.resolve()),
        scenario=profile.scenario,
        labels=profile.labels,
        node_count=len(profile.nodes),
        compile_genome=compile_genome,
        assumptions=assumptions,
    )


def topological_order(nodes: dict[str, Node]) -> list[str]:
    visited: set[str] = set()
    order: list[str] = []

    def visit(node_id: str) -> None:
        if node_id in visited:
            return
        visited.add(node_id)
        node = nodes[node_id]
        for pred in node.predecessors:
            if pred not in nodes:
                raise ValueError(f"Unknown predecessor {pred} for node {node_id}")
            visit(pred)
        order.append(node_id)

    for node_id in nodes:
        visit(node_id)
    return order


def _validate_dag(nodes: dict[str, Node]) -> None:
    order = topological_order(nodes)
    if len(order) != len(nodes):
        raise ValueError("DAG cycle detected in profile nodes")
    for node in nodes.values():
        for pred in node.predecessors:
            if pred not in nodes:
                raise ValueError(f"Unknown predecessor {pred} on node {node.id}")


def cell_config(profile: Profile) -> dict[str, dict[str, Any]]:
    return {cell["id"]: cell for cell in profile.print_cells}
