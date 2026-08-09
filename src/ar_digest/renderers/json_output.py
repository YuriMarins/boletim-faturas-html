"""Machine-readable JSON renderer."""

from __future__ import annotations

import json

from ..models import DigestReport


def render_json(report: DigestReport) -> str:
    payload = {
        "schema_version": "1.0",
        "period": {
            "start": report.period_start.isoformat(),
            "end": report.period_end.isoformat(),
        },
        "currency": report.currency,
        "summary": {
            "input_count": report.input_count,
            "matched_count": report.matched_count,
            "group_count": report.group_count,
            "hidden_group_count": report.hidden_group_count,
            "total_amount": str(report.total_amount),
            "anonymized": report.anonymized,
        },
        "top_groups": [
            {
                "label": line.label,
                "invoice_count": line.invoice_count,
                "total_amount": str(line.total_amount),
                "categories": list(line.categories),
                "statuses": list(line.statuses),
            }
            for line in report.lines
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n"

