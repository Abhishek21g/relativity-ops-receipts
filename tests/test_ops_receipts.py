from __future__ import annotations

import json
from pathlib import Path

import pytest

from relativity_ops_receipts.doctor import diagnose, load_receipt
from relativity_ops_receipts.planner import build_manifest, load_profile, topological_order
from relativity_ops_receipts.simulator import run_from_manifest, simulate

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture
def stennis_profile():
    return load_profile(EXAMPLES / "stennis-ship.yaml")


@pytest.fixture
def compiler_profile():
    return load_profile(EXAMPLES / "powder-to-pad-compiler.yaml")


def test_load_stennis_profile(stennis_profile):
    assert stennis_profile.profile_id == "stennis-ship"
    assert len(stennis_profile.nodes) >= 18


def test_topological_order_no_cycle(stennis_profile):
    order = topological_order(stennis_profile.nodes)
    assert len(order) == len(stennis_profile.nodes)
    assert "TRN-SEA-STENNIS" in order


def test_simulate_produces_schedule(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    assert len(receipt.schedule) == len(stennis_profile.nodes)
    assert receipt.timeline_summary["transport_end_h"] is not None


def test_cli_pipeline(tmp_path):
    out = tmp_path / ".relops"
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    out.mkdir(parents=True)
    manifest_path = out / "manifest.json"
    manifest_path.write_text(json.dumps(manifest.to_dict(), indent=2))
    receipt = run_from_manifest(manifest_path)
    assert receipt.profile_id == "stennis-ship"
    rule_ids = {f.rule_id for f in receipt.doctor_findings}
    assert "AS_BUILT_REVISION_DRIFT" in rule_ids


def test_gate_signoff_missing(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    assert any(f.rule_id == "GATE_SIGNOFF_MISSING" for f in receipt.doctor_findings)


def test_transport_window_miss(stennis_profile):
    stennis_profile.transport_window["latest_depart_h"] = 100
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    assert any(f.rule_id == "STAGE_TRANSPORT_WINDOW_MISS" for f in receipt.doctor_findings)


def test_flight_release_without_ndt_manual(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    # force violation by editing schedule
    for sched in receipt.schedule:
        if sched.node_id == "FR-THRUST-RING":
            sched.scheduled_start_h = 0
    receipt.doctor_findings = diagnose(receipt)
    assert any(f.rule_id == "FLIGHT_RELEASE_WITHOUT_NDT" for f in receipt.doctor_findings)


def test_print_queue_overrun(stennis_profile):
    stennis_profile.constraints["max_queue_wait_h"] = 0
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    assert any(f.rule_id == "PRINT_QUEUE_OVERRUN" for f in receipt.doctor_findings)


def test_sim_revision_drift(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    # PJ-THRUST-RING has as_built R4 != design R3
    assert any(f.rule_id == "AS_BUILT_REVISION_DRIFT" for f in receipt.doctor_findings)


def test_compiler_genome_chain(compiler_profile):
    manifest = build_manifest(EXAMPLES / "powder-to-pad-compiler.yaml", compile_genome=True)
    receipt = simulate(compiler_profile, manifest)
    assert receipt.genome_chain["enabled"] is True
    assert receipt.genome_chain["parts_attested"] == 3
    assert receipt.genome_chain["chain_intact"] is True
    assert not any(f.rule_id == "MISSING_PRINT_GENOME" for f in receipt.doctor_findings)
    assert not any(f.rule_id == "GENOME_CHAIN_BROKEN" for f in receipt.doctor_findings)


def test_missing_genome_when_required(compiler_profile):
    compiler_profile.nodes["PJ-BRACKET-AUX"].powder_lot = None
    manifest = build_manifest(EXAMPLES / "powder-to-pad-compiler.yaml", compile_genome=True)
    receipt = simulate(compiler_profile, manifest)
    assert any(f.rule_id == "MISSING_PRINT_GENOME" for f in receipt.doctor_findings)


def test_factory_checkout_before_transport(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    chk = next(s for s in receipt.schedule if s.node_id == "CHK-S2-FACTORY-FINAL")
    trn = next(s for s in receipt.schedule if s.node_id == "TRN-PORT-LB")
    assert trn.scheduled_start_h >= chk.scheduled_end_h


def test_transport_port_before_sea(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    port = next(s for s in receipt.schedule if s.node_id == "TRN-PORT-LB")
    sea = next(s for s in receipt.schedule if s.node_id == "TRN-SEA-STENNIS")
    assert sea.scheduled_start_h >= port.scheduled_end_h


def test_critical_path_includes_terminal(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    cp = receipt.timeline_summary["critical_path"]
    assert cp[0] != cp[-1]
    assert cp[-1] == "TRN-SEA-STENNIS"


def test_receipt_schema_keys(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    data = receipt.to_dict()
    for key in ("run_id", "profile_id", "doctor_findings", "timeline_summary", "schedule", "assumptions"):
        assert key in data


def test_load_receipt_roundtrip(tmp_path, stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    path = tmp_path / "receipt.json"
    path.write_text(json.dumps(receipt.to_dict(), indent=2))
    loaded = load_receipt(path)
    assert loaded.profile_id == receipt.profile_id


def test_rollback_without_retry(stennis_profile):
    stennis_profile.nodes["PJ-AFT-DOME"].failed = True
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    assert any(f.rule_id == "ROLLBACK_WITHOUT_RETRY_PLAN" for f in receipt.doctor_findings)


def test_alloy_unknown_warn(compiler_profile):
    compiler_profile.nodes["PJ-BRACKET-AUX"].alloy_profile = "UNKNOWN-ALLOY"
    manifest = build_manifest(EXAMPLES / "powder-to-pad-compiler.yaml")
    receipt = simulate(compiler_profile, manifest)
    assert any(f.rule_id == "ALLOY_PROCESS_MISMATCH" for f in receipt.doctor_findings)


def test_release_wave_backlog(stennis_profile):
    stennis_profile.release_wave["max_wave_backlog"] = 0
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    assert any(f.rule_id == "RELEASE_WAVE_BACKLOG" for f in receipt.doctor_findings)


def test_test_stand_not_ready_warn(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    assert any(f.rule_id == "TEST_STAND_NOT_READY" for f in receipt.doctor_findings)


def test_assumption_stale_info(stennis_profile):
    stennis_profile.constraints["assumption_expiry"] = "2025-01-01"
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    assert any(f.rule_id == "ASSUMPTION_STALE" for f in receipt.doctor_findings)


def test_itar_guard_clean(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    assert not any(f.rule_id == "ITAR_SENSITIVE_FIELD" for f in receipt.doctor_findings)


def test_ndt_after_print(stennis_profile):
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    receipt = simulate(stennis_profile, manifest)
    pj = next(s for s in receipt.schedule if s.node_id == "PJ-THRUST-RING")
    ndt = next(s for s in receipt.schedule if s.node_id == "NDT-UT-THRUST-RING")
    assert ndt.scheduled_start_h >= pj.scheduled_end_h


def test_manifest_fields():
    manifest = build_manifest(EXAMPLES / "stennis-ship.yaml")
    data = manifest.to_dict()
    assert data["profile_id"] == "stennis-ship"
    assert data["node_count"] >= 18
