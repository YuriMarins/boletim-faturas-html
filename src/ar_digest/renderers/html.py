"""Email-safe HTML renderer with escaped dynamic content."""

from __future__ import annotations

from html import escape
from importlib.resources import files
import re

from ..models import DigestReport
from .common import format_money, format_period


def _default_template() -> str:
    return files("ar_digest.templates").joinpath("digest_email.html").read_text(encoding="utf-8")


def render_html(report: DigestReport, *, template: str | None = None) -> str:
    """Render standalone HTML suitable for conservative email clients."""

    rows: list[str] = []
    for position, line in enumerate(report.lines, start=1):
        rows.append(
            "<tr>"
            '<td valign="top" style="padding:12px 8px 12px 0;border-bottom:1px solid #ececec;color:#1b1b1b;">'
            '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="width:100%;border-collapse:collapse;"><tr>'
            '<td width="34" valign="top" style="padding:0 8px 0 0;color:#b3140a;font-family:\'Arial Narrow\',Arial,sans-serif;font-size:12px;line-height:18px;font-weight:700;">'
            + f"{position:02d}"
            + "</td>"
            '<td valign="top" style="padding:0;color:#1b1b1b;font-size:13px;line-height:18px;">'
            + "<strong>"
            + escape(line.label)
            + "</strong><br>"
            '<span style="color:#77736c;font-family:\'Arial Narrow\',Arial,sans-serif;font-size:10px;line-height:15px;letter-spacing:.4px;text-transform:uppercase;">'
            + escape(", ".join(line.categories))
            + "</span></td></tr></table></td>"
            '<td align="center" valign="top" style="padding:12px 8px;border-bottom:1px solid #ececec;color:#c2700c;font-weight:700;">'
            + str(line.invoice_count)
            + "</td>"
            '<td align="right" valign="top" style="padding:12px 0 12px 8px;border-bottom:1px solid #ececec;color:#b3140a;font-weight:700;">'
            + escape(format_money(line.total_amount, report.currency))
            + "</td>"
            "</tr>"
        )
    if not rows:
        rows.append(
            '<tr><td colspan="3" align="center" '
            'style="padding:24px;color:#77736c;border-bottom:1px solid #ececec;font-style:italic;">'
            "Nenhuma fatura corresponde aos filtros deste período.</td></tr>"
        )

    values = {
        "title": "Boletim semanal",
        "preheader": "Totais agregados do período, com identidades protegidas por padrão.",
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

    def replace_placeholder(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in values:
            return match.group(0)
        value = values[key]
        return value if key == "rows" else escape(value)

    return re.sub(r"{{([a-z_]+)}}", replace_placeholder, rendered)
