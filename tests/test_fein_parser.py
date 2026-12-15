"""Tests for the RAM-only Zero-PII FEIN / FIPRE PDF parser."""

from __future__ import annotations

import pytest
from fpdf import FPDF

from src.fein_parser import (
    MAX_PDF_BYTES,
    EncryptedPDFError,
    FeinParserError,
    parse_fein_pdf,
    parse_fein_text_deterministic,
    redact_pii,
    sanitize_filename,
    validate_pdf_bytes,
)


def _make_sample_pdf_bytes(lines: list[str]) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in lines:
        pdf.cell(0, 8, line, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def test_validate_pdf_magic_bytes_size_and_encrypted_detection() -> None:
    assert sanitize_filename("../../evil/my fein?.pdf") == "my_fein_.pdf"

    with pytest.raises(FeinParserError, match="vacío"):
        validate_pdf_bytes(b"")

    with pytest.raises(FeinParserError, match="5 MB"):
        validate_pdf_bytes(b"%PDF-1.7" + b"0" * (MAX_PDF_BYTES + 1))

    with pytest.raises(FeinParserError, match="%PDF-"):
        validate_pdf_bytes(b"NOT_A_PDF_FILE")

    with pytest.raises(EncryptedPDFError, match="contraseña"):
        validate_pdf_bytes(b"%PDF-1.7\n1 0 obj << /Encrypt 2 0 R >> endobj")


def test_zero_pii_redaction_strips_spanish_sensitive_data() -> None:
    raw = (
        "Titular: Juan Perez Garcia\n"
        "NIF: 12345678Z\n"
        "IBAN: ES91 2100 0418 4502 0005 1332\n"
        "Email: juan.perez@example.es\n"
        "Telefono: +34 612 345 678\n"
        "Domicilio: Calle Mayor 14, Madrid\n"
        "Importe del prestamo: 220.000,00 EUR\n"
        "TIN: 2,65 %\n"
    )
    redacted = redact_pii(raw)
    assert "Juan Perez Garcia" not in redacted
    assert "12345678Z" not in redacted
    assert "2100 0418" not in redacted
    assert "juan.perez@example.es" not in redacted
    assert "612 345 678" not in redacted
    assert "Calle Mayor 14" not in redacted
    assert "220.000,00" in redacted
    assert "2,65 %" in redacted


def test_level1_deterministic_fein_extraction_in_ram() -> None:
    pdf_bytes = _make_sample_pdf_bytes(
        [
            "FICHA EUROPEA DE INFORMACION NORMALIZADA (FEIN)",
            "Entidad: Banco Santander S.A.",
            "Hipoteca Fija Bonificada",
            "Importe del prestamo: 224.000,00 EUR",
            "Plazo: 30 anos",
            "TIN: 2,65 %",
            "TAE: 3,12 %",
            "Comision de apertura: 0,00 %",
        ],
    )
    result = parse_fein_pdf(pdf_bytes, filename="fein_santander.pdf")
    assert result.status == "parsed"
    assert result.extraction_level == "level1_deterministic"
    assert result.bank_detected == "Santander"
    assert result.modality == "fija"
    assert str(result.loan_amount) == "224000.00"
    assert result.term_years == 30
    assert str(result.tin_pct) == "2.65"
    assert str(result.tae_pct) == "3.12"
    assert result.fields_needing_review == []


def test_level3_needs_review_when_incomplete() -> None:
    res = parse_fein_text_deterministic("Documento bancario ING sin cifras completas")
    assert res.status == "needs_review"
    assert res.extraction_level == "level3_review"
    assert res.bank_detected == "ING"
    assert "loan_amount" in res.fields_needing_review
