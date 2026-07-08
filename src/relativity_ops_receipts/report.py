from __future__ import annotations

import json
from pathlib import Path

from relativity_ops_receipts.doctor import load_receipt


def export_json(receipt_path: Path) -> str:
    data = json.loads(receipt_path.read_text())
    return json.dumps(data, indent=2) + "\n"


def format_report_markdown(receipt_path: Path) -> str:
    receipt = load_receipt(receipt_path)
    lines = [
        f"# Print-to-Launch Ops Receipt — {receipt.profile_id}",
        "",
        f"**Run ID:** `{receipt.run_id}`  ",
        f"**Generated:** {receipt.generated_at}  ",
        f"**Labels:** {', '.join(receipt.labels)}",
        "",
        "## Timeline summary",
        "",
    ]
    for key, value in receipt.timeline_summary.items():
        lines.append(f"- **{key}:** {value}")
    lines.extend(["", "## Doctor findings", ""])
    if not receipt.doctor_findings:
        lines.append("_No findings — all constraints passed._")
    else:
        for f in receipt.doctor_findings:
            lines.append(f"- **[{f.severity}] {f.rule_id}** — {f.message}")
    lines.extend(["", "## Assumptions", ""])
    for assumption in receipt.assumptions:
        lines.append(f"- {assumption}")
    lines.append("")
    return "\n".join(lines)
