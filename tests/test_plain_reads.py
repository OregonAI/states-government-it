"""Seam: `src.ingest_common.pdf_to_text`. Every PDF is read by the toolkit's reader (corpus_toolkit.pdf_to_text), whose glyph and
page checks refuse text it cannot vouch for, except the files `PLAIN_READS` lists by sha256: those the toolkit refuses and this
corpus reads with plain `pdftotext -layout`, for the reason recorded there."""
import hashlib
from pathlib import Path

import pytest
from corpus_toolkit import pdf_to_text as toolkit
from corpus_toolkit.pdf_ligatures import check_ligature_glyphs

from src import ingest_ocr, states
from src.ingest_common import PLAIN_READS, pdf_to_text

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOTS = ROOT / "_meta" / "snapshots"
LOUISIANA = (SNAPSHOTS / "la-ots-end-user-agreement.pdf").read_bytes()
FIREWALL = (SNAPSHOTS / "nj-njoit-15-03.pdf").read_bytes()


def test_a_pdf_that_drops_a_letter_is_refused():
    # The plain read of this policy says "confgure" and "frewalls": no U+FFFD, so nothing here noticed until the toolkit's check.
    with pytest.raises(ValueError, match="glyph code 0x001D"):
        pdf_to_text(FIREWALL)


def test_a_listed_file_is_read_and_the_same_file_with_other_bytes_is_not():
    assert "End User Agreement" in pdf_to_text(LOUISIANA)
    with pytest.raises(ValueError):
        pdf_to_text(LOUISIANA + b"\n")


def refuse_by_glyphs(raw):
    with pytest.raises(ValueError, match="glyph code"):
        check_ligature_glyphs(raw)


def refuse_by_pages(raw):
    check_ligature_glyphs(raw)          # a file listed for its pages is still held to this one
    with pytest.raises(ValueError, match="letters of the repaired page|pdftohtml"):
        toolkit.pdf_to_text(raw)


@pytest.mark.parametrize("sha", sorted(PLAIN_READS))
def test_each_listed_file_is_held_here_and_still_refused_by_the_check_its_entry_names(sha):
    # An entry nobody needs any more (a revised PDF, or a toolkit that reads the file) must go.
    sid, check, reason = PLAIN_READS[sha]
    raw = (SNAPSHOTS / f"{sid}.pdf").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sha and reason
    {"glyphs": refuse_by_glyphs, "pages": refuse_by_pages}[check](raw)


def test_a_file_listed_for_its_pages_still_gets_the_glyph_check(monkeypatch):
    sha = hashlib.sha256(FIREWALL).hexdigest()
    monkeypatch.setitem(PLAIN_READS, sha, ("x", "pages", "test"))
    with pytest.raises(ValueError, match="glyph code 0x001D"):
        pdf_to_text(FIREWALL)


@pytest.mark.parametrize("read", [
    lambda raw: ingest_ocr._compose(raw, [5], ["a scanned page"]),
    lambda raw: states.modules()["new-mexico"]._pdf_pages(raw),
    lambda raw: states.modules()["wisconsin"]._chapter_pdf_lines(raw),
], ids=["part-scanned", "new-mexico", "wisconsin"])
def test_the_paths_that_run_pdftotext_themselves_refuse_a_dropped_letter_too(read):
    with pytest.raises(ValueError, match="glyph code 0x001D"):
        read(FIREWALL)


def test_page_fixes_are_refused_for_a_file_the_toolkit_reads():
    # The toolkit's reader takes no page fixes; dropping them silently would commit the unrepaired text.
    with pytest.raises(ValueError, match="page_fixes"):
        pdf_to_text(FIREWALL, page_fixes={3: str.upper})


PROOF = {("JMVXCA+MyriadPro-Regular", 0x1D): {3: 3, 4: 2}}


def test_a_glyph_proof_is_refused_for_a_listed_file():
    # The plain read takes no proof, so one passed with it would be ignored.
    with pytest.raises(ValueError, match="PLAIN_READS"):
        pdf_to_text(LOUISIANA, ligature_glyphs=PROOF, word_fixes=str)


@pytest.mark.parametrize("args", [{"ligature_glyphs": PROOF}, {"word_fixes": str}], ids=["proof", "fixes"])
def test_a_proof_and_the_words_it_proves_are_only_taken_together(args):
    # The proof alone would let the PDF be read and commit "confgure".
    with pytest.raises(ValueError, match="go together"):
        pdf_to_text(FIREWALL, **args)
