from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from relativity_ops_receipts.doctor import diagnose, load_receipt
from relativity_ops_receipts.planner import build_manifest
from relativity_ops_receipts.report import export_json, format_report_markdown
from relativity_ops_receipts.simulator import run_from_manifest, simulate, write_receipt
from relativity_ops_receipts.planner import load_profile


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (ValueError, FileNotFoundError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="relops",
        description="Print-to-Launch Ops Receipts — additive manufacturing lifecycle compiler.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="Load profile YAML and write run manifest.")
    plan.add_argument("--profile", type=Path, required=True)
    plan.add_argument("--out", type=Path, default=Path(".relops"))
    plan.add_argument("--compile-genome", action="store_true")
    plan.set_defaults(handler=_cmd_plan)

    run = sub.add_parser("run", help="Simulate lifecycle timeline from manifest.")
    run.add_argument("--manifest", type=Path, required=True)
    run.add_argument("--out", type=Path, default=Path(".relops"))
    run.add_argument("--compile-genome", action="store_true")
    run.set_defaults(handler=_cmd_run)

    doctor = sub.add_parser("doctor", help="Run doctor rules on a receipt.")
    doctor.add_argument("--receipt", type=Path, required=True)
    doctor.add_argument("--strict", action="store_true")
    doctor.add_argument("--json", action="store_true", dest="as_json")
    doctor.set_defaults(handler=_cmd_doctor)

    report = sub.add_parser("report", help="Export receipt summary.")
    report.add_argument("--receipt", type=Path, required=True)
    report.add_argument("--json", action="store_true", dest="as_json")
    report.add_argument("--out", type=Path, default=None)
    report.set_defaults(handler=_cmd_report)

    return parser


def _cmd_plan(args: argparse.Namespace) -> int:
    manifest = build_manifest(args.profile, compile_genome=args.compile_genome)
    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / "manifest.json"
    manifest_path.write_text(json.dumps(manifest.to_dict(), indent=2) + "\n")
    print(manifest_path)
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    receipt = run_from_manifest(args.manifest, compile_genome=args.compile_genome)
    receipt_path = write_receipt(receipt, args.out)
    print(receipt_path)
    slack = receipt.timeline_summary.get("critical_path_slack_h", 0)
    print(f"critical_path_slack_h={slack}")
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    receipt = load_receipt(args.receipt)
    findings = diagnose(receipt)
    if args.as_json:
        print(json.dumps([f.to_dict() for f in findings], indent=2))
    else:
        if not findings:
            print("ok: no findings")
        for finding in findings:
            print(f"[{finding.severity}] {finding.rule_id}: {finding.message}")
    has_fail = any(f.severity == "FAIL" for f in findings)
    has_warn = any(f.severity == "WARN" for f in findings)
    if args.strict and (has_fail or has_warn):
        return 2
    return 2 if has_fail else 0


def _cmd_report(args: argparse.Namespace) -> int:
    payload = export_json(args.receipt) if args.as_json else format_report_markdown(args.receipt)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload)
        print(args.out)
    else:
        print(payload, end="" if payload.endswith("\n") else "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
