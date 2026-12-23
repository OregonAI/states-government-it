"""Seam: `src.ingest_common.pdf_to_text`, the shared PDF reader. A PDF whose text holds the replacement character
(U+FFFD) is refused unless every word of it has a mapping the caller has proven from the PDF (issue #89)."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from src import ingest as ing
from src import ingest_ocr as ocr
from src import states
from src.ingest_common import _LIGATURES, pdf_to_text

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
    # word for word, the rest is what pdftotext itself reads, with each mark written as the "f" the page prints
    read = subprocess.run(["pdftotext", "-layout", "-", "-"], input=WAIVER, capture_output=True, check=True).stdout
    assert text.split() == read.decode("utf-8").replace("\ufffd", "f").translate(str.maketrans(_LIGATURES)).split()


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


# ---- every other place a PDF becomes text ------------------------------------------------------

def bad_poppler(monkeypatch):
    def fake(cmd, *args, **kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout=b"Pages: 4\nModDate: x\n16.971 A \xff " * 40)
    monkeypatch.setattr(subprocess, "run", fake)


class Served:
    """A fetcher that serves one PDF."""
    def get(self, url):
        return type("R", (), {"body": b"%PDF-1.4"})()


def nm_snapshot(tmp_path):
    src = {"id": "x", "doc_type": "statute", "url": "u", "slice": {"article": "27"}}
    states.hook("new-mexico", "snapshot")(src, Served(), tmp_path / "x.json", True)


def wi_slice(tmp_path):
    states.to_text(b"%PDF-1.4", "pdf", "statute", "wisconsin",
                   {"section_start": "16.971", "section_end_before": "16.972"})


def wy_moddate(tmp_path):
    states.modules()["wyoming"]._pdf_moddate(b"%PDF-1.4")


def ocr_page_count(tmp_path):
    ocr.ocr_scan({"id": "x", "ocr": [2]}, b"%PDF-1.4", None, vocab=set())


@pytest.mark.parametrize("read", [nm_snapshot, wi_slice, wy_moddate, ocr_page_count])
def test_every_poppler_reading_is_strict(read, tmp_path, monkeypatch):
    bad_poppler(monkeypatch)
    with pytest.raises(ValueError, match="not valid UTF-8"):
        read(tmp_path)


def test_a_slice_a_state_cuts_is_refused_too(monkeypatch):
    monkeypatch.setitem(states.modules(), "sliceland",
                        type("M", (), {"to_text": staticmethod(lambda *a: "Of\ufffdice of the CIO\n")}))
    with pytest.raises(ValueError, match="U\\+FFFD"):
        states.to_text(b"%PDF-1.4", "pdf", "statute", "sliceland", {"section_start": "a"})


def test_a_new_mexico_bundle_holding_a_replacement_character_is_refused():
    bundle = json.dumps({"format": "nmos-chapter-slice/1", "article": "27",
                         "pages": ["ARTICLE 27\nOf\ufffdice of the CIO"]}).encode()
    with pytest.raises(ValueError, match="U\\+FFFD"):
        states.to_text(bundle, "json", "statute", "new-mexico", {"article": "27"})


@pytest.mark.skipif(shutil.which("ocrmypdf") is None and not os.environ.get("CI"), reason="ocrmypdf not installed")
def test_the_text_layer_pages_of_a_part_scanned_pdf_are_refused_too(tmp_path, monkeypatch):
    run = subprocess.run

    def lossy_layer(cmd, *args, **kwargs):
        done = run(cmd, *args, **kwargs)
        if cmd[0] == "pdftotext" and cmd[3] == "1":          # page 1, the one with a text layer
            done.stdout = "Of\ufffdice of the Governor\n".encode() + done.stdout
        return done
    monkeypatch.setattr(subprocess, "run", lossy_layer)
    mixed = (FIX / "california" / "ca-eo-n-30-25-mixed.pdf").read_bytes()
    src = {"id": "x", "ocr": [2, 3, 4], "doc_type": "executive_order", "jurisdiction": "california",
           "citation": "Executive Order N-30-25"}
    with pytest.raises(ValueError, match="U\\+FFFD"):
        ocr.ocr_scan(src, mixed, None, paddle=lambda p: (FIX / "california" / "ca-eo-n-30-25-mixed.paddle.txt").read_text(), vocab=ocr.ocr_vocabulary(ing.CONFIG))
