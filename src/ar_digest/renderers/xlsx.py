"""Optional XLSX renderer; openpyxl is imported only when requested."""

from __future__ import annotations

from io import BytesIO

from ..models import DigestReport


class OptionalXlsxDependencyError(RuntimeError):
    """Raised when XLSX output is requested without the optional dependency."""


def _safe_spreadsheet_text(value: str) -> str:
    if value.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def render_xlsx(report: DigestReport) -> bytes:
    """Render an XLSX workbook in memory."""

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
    except ImportError as exc:
        raise OptionalXlsxDependencyError(
            "XLSX requires the optional dependency: pip install 'ar-digest[xlsx]'"
        ) from exc

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Resumo semanal"
    sheet.append(["Resumo semanal de faturas"])
    sheet.append(["Periodo", report.period_start.isoformat(), report.period_end.isoformat()])
    sheet.append(["Moeda", report.currency])
    sheet.append(["Faturas filtradas", report.matched_count])
    sheet.append(["Total", float(report.total_amount)])
    sheet.append([])
    sheet.append(["Cliente", "Faturas", "Categorias", "Status", "Total"])
    for line in report.lines:
        sheet.append(
            [
                _safe_spreadsheet_text(line.label),
                line.invoice_count,
                _safe_spreadsheet_text(", ".join(line.categories)),
                _safe_spreadsheet_text(", ".join(line.statuses)),
                float(line.total_amount),
            ]
        )

    title_fill = PatternFill("solid", fgColor="16324F")
    header_fill = PatternFill("solid", fgColor="DCEAF7")
    sheet["A1"].font = Font(color="FFFFFF", bold=True, size=14)
    sheet["A1"].fill = title_fill
    sheet.merge_cells("A1:E1")
    for cell in sheet[7]:
        cell.font = Font(bold=True, color="16324F")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    for row_number in range(8, sheet.max_row + 1):
        sheet.cell(row=row_number, column=5).number_format = '#,##0.00'
    sheet["B5"].number_format = '#,##0.00'
    sheet.freeze_panes = "A8"
    sheet.auto_filter.ref = f"A7:E{max(7, sheet.max_row)}"
    widths = {"A": 28, "B": 12, "C": 28, "D": 22, "E": 18}
    for column, width in widths.items():
        sheet.column_dimensions[column].width = width
    sheet.sheet_view.showGridLines = False

    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()

