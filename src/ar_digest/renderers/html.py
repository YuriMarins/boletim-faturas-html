"""Email-safe HTML renderer with escaped dynamic content."""

from __future__ import annotations

from html import escape
from importlib.resources import files

from ..models import DigestReport
from .common import format_money, format_period


def _default_template() -> str:
    return files("ar_digest.templates").joinpath("digest_email.html").read_text(encoding="utf-8")


def render_html(report: DigestReport, *, template: str | None = None) -> str:
    """Render standalone HTML suitable for conservative email clients."""

    rows: list[str] = []
    for line in report.lines:
        rows.append(
            "<tr>"
            '<td style="padding:12px;border-bottom:1px solid #e5e7eb;color:#111827;">'
            + escape(line.label)
            + "</td>"
            '<td align="center" style="padding:12px;border-bottom:1px solid #e5e7eb;color:#374151;">'
            + str(line.invoice_count)
            + "</td>"
            '<td style="padding:12px;border-bottom:1px solid #e5e7eb;color:#374151;">'
            + escape(", ".join(line.categories))
            + "</td>"
            '<td align="right" style="padding:12px;border-bottom:1px solid #e5e7eb;color:#111827;font-weight:600;">'
            + escape(format_money(line.total_amount, report.currency))
            + "</td>"
            "</tr>"
        )
    if not rows:
        rows.append(
            '<tr><td colspan="4" align="center" '
            'style="padding:24px;color:#6b7280;border-bottom:1px solid #e5e7eb;">'
            "Nenhuma fatura corresponde aos filtros deste periodo.</td></tr>"
        )

    values = {
        "title": "Resumo semanal de faturas",
        "preheader": "Totais agregados do periodo, com identidades protegidas por padrao.",
        "period": format_period(report.period_start, report.period_end),
        "total_amount": format_money(report.total_amount, report.currency),
        "matched_count": str(report.matched_count),
        "group_count": str(report.group_count),
        "privacy_label": "Identidades pseudonimizadas" if report.anonymized else "Identidades visiveis",
        "rows": "".join(rows),
        "top_note": (
            f"Exibindo {len(report.lines)} grupos; {report.hidden_group_count} fora do top."
            if report.hidden_group_count
            else f"Exibindo {len(report.lines)} grupos."
        ),
    }
    rendered = template if template is not None else _default_template()
    for key, value in values.items():
        rendered = rendered.replace("{{" + key + "}}", escape(value) if key != "rows" else value)
    return rendered

