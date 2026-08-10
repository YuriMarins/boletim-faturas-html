"""Generate the deterministic, fully synthetic HTML used by the showcase."""

from __future__ import annotations

import argparse
import csv
import hashlib
from datetime import date
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_CSV = PROJECT_ROOT / "examples" / "sample_invoices.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "showcase" / "boletim_faturas_demo.html"
WINDOW_START = date(2026, 7, 27)
WINDOW_END = date(2026, 8, 2)
SHOWCASE_KEY = "ar-digest-showcase-synthetic-key-2026"

sys.path.insert(0, str(PROJECT_ROOT / "src"))

from ar_digest import DigestFilters, HmacAnonymizer, WeekWindow, build_digest_from_repository  # noqa: E402
from ar_digest.adapters import CsvInvoiceRepository  # noqa: E402
from ar_digest.renderers import render_html  # noqa: E402


def _source_identities(path: Path) -> tuple[str, ...]:
    """Validate the demo fixture and return values forbidden in the output."""

    synthetic_name_markers = (
        "demo",
        "ficticia",
        "simulada",
        "exemplo",
        "sintetico",
        "demonstracao",
    )
    forbidden: set[str] = set()
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        for row_number, row in enumerate(csv.DictReader(stream), start=2):
            invoice_id = row.get("invoice_id", "").strip()
            customer_id = row.get("customer_id", "").strip()
            customer_name = row.get("customer_name", "").strip()
            if not invoice_id.startswith("DEMO-INV-"):
                raise ValueError(f"linha {row_number}: invoice_id não está marcado como sintético")
            if not customer_id.startswith("DEMO-CUST-"):
                raise ValueError(f"linha {row_number}: customer_id não está marcado como sintético")
            if not any(marker in customer_name.casefold() for marker in synthetic_name_markers):
                raise ValueError(f"linha {row_number}: nome não está marcado como sintético")
            forbidden.update((invoice_id, customer_id, customer_name))
    if not forbidden:
        raise ValueError("o CSV de demonstração está vazio")
    return tuple(sorted(forbidden, key=lambda value: (-len(value), value)))


def _add_showcase_banner(html: str) -> str:
    marker = "<!-- SHOWCASE_BANNER_ANCHOR -->"
    if html.count(marker) != 1:
        raise ValueError("não foi possível localizar a âncora do banner de demonstração")
    banner = """<tr>
              <td bgcolor="#b3140a" style="padding:8px 32px;background:#b3140a;color:#ffffff;text-align:center;font-family:'Arial Narrow',Arial,sans-serif;font-size:10px;line-height:16px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;">
                Demonstração visual · Dados 100% sintéticos
              </td>
            </tr>"""
    return html.replace(marker, banner, 1)


def build_showcase_html() -> str:
    forbidden = _source_identities(SOURCE_CSV)
    report = build_digest_from_repository(
        CsvInvoiceRepository(SOURCE_CSV),
        WeekWindow(WINDOW_START, WINDOW_END),
        filters=DigestFilters(currency="BRL"),
        top_n=5,
        anonymizer=HmacAnonymizer(SHOWCASE_KEY),
    )
    if not report.anonymized:
        raise ValueError("a demonstração visual deve permanecer anonimizada")

    html = _add_showcase_banner(render_html(report))
    for source_value in forbidden:
        if source_value in html:
            raise ValueError("a verificação de privacidade encontrou uma identidade de origem")
    if "<script" in html.casefold() or "http://" in html or "https://" in html:
        raise ValueError("o HTML de demonstração contém recurso externo ou script")
    return html


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Gera o HTML visual determinístico e sintético do showcase."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="confere se o arquivo existente corresponde exatamente ao gerador",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    expected = build_showcase_html().encode("utf-8")
    output = args.output.resolve()

    if args.check:
        if not output.is_file() or output.read_bytes() != expected:
            print("Demonstração visual ausente ou desatualizada.", file=sys.stderr)
            return 1
        action = "Validado"
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(expected)
        action = "Gerado"

    try:
        display_path = output.relative_to(PROJECT_ROOT)
    except ValueError:
        display_path = output
    checksum = hashlib.sha256(expected).hexdigest()
    print(f"{action}: {display_path} (sha256 {checksum})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
