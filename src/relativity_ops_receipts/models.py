from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Node:
    id: str
    type: str
    duration_h: float
    predecessors: list[str] = field(default_factory=list)
    cell: str | None = None
    alloy_profile: str | None = None
    design_rev: str | None = None
    as_built_rev: str | None = None
    sim_rev: str | None = None
    signoff: list[str] | None = None
    method: str | None = None
    retry_policy: str | None = None
    failed: bool = False
    signoffs_satisfied: list[str] = field(default_factory=list)
    powder_lot: str | None = None
    genome_parent: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v not in (None, [], False)}


@dataclass
class Profile:
    profile_id: str
    scenario: str
    labels: list[str]
    nodes: dict[str, Node]
    transport_window: dict[str, float]
    release_wave: dict[str, float | int]
    print_cells: list[dict[str, Any]]
    alloy_profiles: list[dict[str, str]]
    constraints: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "profile_id": self.profile_id,
            "scenario": self.scenario,
            "labels": self.labels,
            "nodes": {nid: n.to_dict() for nid, n in self.nodes.items()},
            "transport_window": self.transport_window,
            "release_wave": self.release_wave,
            "print_cells": self.print_cells,
            "alloy_profiles": self.alloy_profiles,
            "constraints": self.constraints,
        }


@dataclass
class NodeSchedule:
    node_id: str
    node_type: str
    earliest_start_h: float
    scheduled_start_h: float
    scheduled_end_h: float
    queue_wait_h: float
    slack_h: float
    on_critical_path: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    node_id: str | None = None
    observed: Any = None
    threshold: Any = None

    def to_dict(self) -> dict[str, Any]:
        data = {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "message": self.message,
        }
        if self.node_id:
            data["node_id"] = self.node_id
        if self.observed is not None:
            data["observed"] = self.observed
        if self.threshold is not None:
            data["threshold"] = self.threshold
        return data


@dataclass
class Manifest:
    run_id: str
    profile_id: str
    profile_path: str
    scenario: str
    labels: list[str]
    node_count: int
    compile_genome: bool
    assumptions: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Receipt:
    run_id: str
    profile_id: str
    generated_at: str
    labels: list[str]
    constraints: dict[str, int]
    doctor_findings: list[Finding]
    timeline_summary: dict[str, Any]
    schedule: list[NodeSchedule]
    genome_chain: dict[str, Any]
    assumptions: list[str]
    profile: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "profile_id": self.profile_id,
            "generated_at": self.generated_at,
            "labels": self.labels,
            "constraints": self.constraints,
            "doctor_findings": [f.to_dict() for f in self.doctor_findings],
            "timeline_summary": self.timeline_summary,
            "schedule": [s.to_dict() for s in self.schedule],
            "genome_chain": self.genome_chain,
            "assumptions": self.assumptions,
        }
