"""Seam: `src.ingest_common.pdf_to_text`, the shared PDF reader. A PDF whose text holds the replacement character
(U+FFFD) is refused unless every word of it has a mapping the caller has proven from the PDF (issue #89)."""
import subprocess
from pathlib import Path

import pytest

from src.ingest_common import pdf_to_text

FIX = Path(__file__).resolve().parent / "fixtures"
# Real PDF MaineIT serves: its Cambria draws "f" before "i" with a glyph the font maps to U+FFFD.
WAIVER = (FIX / "maine" / "oit-waiver.pdf").read_bytes()


def test_a_pdf_with_a_replacement_character_is_refused():
    with pytest.raises(ValueError, match="U\\+FFFD"):
        pdf_to_text(WAIVER)


WAIVER_HOLES = {"Identi\ufffdication": "Identification", "Justi\ufffdication": "Justification"}


def test_proven_words_are_restored_and_nothing_else_changes():
    text = pdf_to_text(WAIVER, ligature_holes=WAIVER_HOLES)
    assert "Identification Authentication Policy" in text and "5.1.3 Justification:" in text
    assert "\ufffd" not in text


def test_one_unproven_word_still_refuses_the_pdf():
    with pytest.raises(ValueError, match="Justi"):
        pdf_to_text(WAIVER, ligature_holes={"Identi\ufffdication": "Identification"})


@pytest.mark.parametrize("holes", [{"Identification": "Identity"}, {"Identi\ufffdication": "Identi\ufffdication"}])
def test_a_mapping_must_take_a_damaged_word_to_an_undamaged_one(holes):
    with pytest.raises(ValueError, match="mapping"):
        pdf_to_text(WAIVER, ligature_holes=holes)


def test_a_mapping_replaces_whole_words_only():
    # "cation" would match inside "Identi\ufffdication" if parts of words were replaced
    with pytest.raises(ValueError, match="U\\+FFFD"):
        pdf_to_text(WAIVER, ligature_holes={"\ufffdication": "fication"})


def test_poppler_output_that_is_not_utf8_is_refused_not_turned_into_replacement_characters(monkeypatch):
    # A lenient decode would write U+FFFD, which a mapping naming U+FFFD words would then "restore".
    def fake_pdftotext(*args, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout=b"Identi\xffication " * 40)
    monkeypatch.setattr(subprocess, "run", fake_pdftotext)
    with pytest.raises(ValueError, match="not valid UTF-8"):
        pdf_to_text(WAIVER, ligature_holes={"Identi\ufffdication": "Identification"})
