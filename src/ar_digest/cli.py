"""Command-line interface for local, explicit artifact generation."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Sequence

from .adapters import CsvInvoiceRepository, CsvRowError, CsvSchemaError
from .anonymize import HmacAnonymizer
from .core import DigestFilters, MixedCurrencyError, build_digest_from_repository
from .dates import weekly_window
from .models import DigestReport
from .renderers import OptionalXlsxDependencyError, render_html, render_json, render_xlsx


def _iso_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use YYYY-MM-DD") from exc


def _decimal(value: str) -> Decimal:
    try:
        parsed = Decimal(value)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("use a decimal number") from exc
    if not parsed.is_finite():
        raise argparse.ArgumentTypeError("use a finite decimal number")
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ar-digest",
        description="Gera um boletim semanal de faturas com anonimizacao por padrao.",
    )
    parser.add_argument("--input", required=True, type=Path, help="CSV de entrada")
    parser.add_argument("--output-dir", required=True, type=Path, help="diretorio de saida")
    parser.add_argument(
        "--reference-date",
        type=_iso_date,
        help="data de referencia YYYY-MM-DD (padrao: hoje)",
    )
    parser.add_argument(
        "--week-offset",
        type=int,
        default=-1,
        help="0 para a semana atual, -1 para a anterior (padrao: -1)",
    )
    parser.add_argument(
        "--week-start",
        choices=("monday", "sunday"),
        default="monday",
        help="primeiro dia da semana (padrao: monday)",
    )
    parser.add_argument("--status", action="append", default=[], help="status aceito; repetivel")
    parser.add_argument("--category", action="append", default=[], help="categoria aceita; repetivel")
    parser.add_argument("--currency", help="filtra uma unica moeda, por exemplo BRL")
    parser.add_argument("--min-amount", type=_decimal, help="valor minimo por fatura")
    parser.add_argument("--max-amount", type=_decimal, help="valor maximo por fatura")
    parser.add_argument("--top", type=int, default=10, help="numero maximo de grupos (padrao: 10)")
    parser.add_argument(
        "--format",
        dest="formats",
        action="append",
        choices=("html", "json", "xlsx"),
        help="formato de saida; repetivel (padrao: html e json)",
    )
    parser.add_argument("--template", type=Path, help="template HTML alternativo")
    parser.add_argument(
        "--reveal-identities",
        action="store_true",
        help="opt-in: inclui nomes originais nos artefatos",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="substitui artefatos existentes com o mesmo periodo",
    )
    return parser


def _render_artifacts(
    report: DigestReport,
    formats: Sequence[str],
    template: str | None,
) -> dict[str, str | bytes]:
    # Kept separate so all optional-dependency checks happen before file writes.
    artifacts: dict[str, str | bytes] = {}
    for output_format in formats:
        if output_format == "html":
            artifacts["html"] = render_html(report, template=template)
        elif output_format == "json":
            artifacts["json"] = render_json(report)
        elif output_format == "xlsx":
            artifacts["xlsx"] = render_xlsx(report)
    return artifacts


def _write_atomic(path: Path, content: str | bytes) -> None:
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        if isinstance(content, bytes):
            temporary.write_bytes(content)
        else:
            temporary.write_text(content, encoding="utf-8", newline="\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.top < 1:
        parser.error("--top must be at least 1")

    try:
        reference = args.reference_date or date.today()
        week_starts_on = 0 if args.week_start == "monday" else 6
        window = weekly_window(
            reference,
            week_offset=args.week_offset,
            week_starts_on=week_starts_on,
        )
        filters = DigestFilters(
            statuses=frozenset(args.status),
            categories=frozenset(args.category),
            currency=args.currency,
            minimum_amount=args.min_amount,
            maximum_amount=args.max_amount,
        )
        key = os.environ.get("AR_DIGEST_ANONYMIZATION_KEY")
        anonymizer = HmacAnonymizer(key)
        repository = CsvInvoiceRepository(args.input)
        report = build_digest_from_repository(
            repository,
            window,
            filters=filters,
            top_n=args.top,
            anonymize=not args.reveal_identities,
            anonymizer=anonymizer,
        )
        template = args.template.read_text(encoding="utf-8") if args.template else None
        formats = tuple(dict.fromkeys(args.formats or ("html", "json")))
        artifacts = _render_artifacts(report, formats, template)
    except FileNotFoundError:
        parser.error("an input or template file was not found")
    except PermissionError:
        parser.error("permission denied while reading an input or template file")
    except (CsvSchemaError, CsvRowError, MixedCurrencyError, OptionalXlsxDependencyError, ValueError) as exc:
        parser.error(str(exc))

    basename = f"digest_{window.start.isoformat()}_{window.end.isoformat()}"
    targets = {extension: args.output_dir / f"{basename}.{extension}" for extension in artifacts}
    existing = [path.name for path in targets.values() if path.exists()]
    if existing and not args.force:
        parser.error("output already exists; use --force to replace it: " + ", ".join(existing))

    try:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for extension, content in artifacts.items():
            _write_atomic(targets[extension], content)
    except PermissionError:
        parser.error("permission denied while writing output")
    except OSError:
        parser.error("could not write output")

    generated = ", ".join(path.name for path in targets.values())
    print(f"Gerados {len(targets)} artefatos: {generated}")
    return 0


def entrypoint() -> None:
    raise SystemExit(main())


if __name__ == "__main__":  # pragma: no cover
    entrypoint()
