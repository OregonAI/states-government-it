"""Maine: the maine.gov web pages that are themselves instruments (the Governor's order page, MaineIT's Prohibited
Technologies and Digital Signatures pages, the Bureau of Human Resources' policy page), and the identity of the
statute chapters, rules and executive orders. Hooks are described in src/states/__init__.py.

The Revisor of Statutes serves each chapter of the Maine Revised Statutes as a Word file (`title5ch164.docx`), the
Secretary of State serves each rule chapter as a Word file, and MaineIT serves its policies as PDFs: all three are read
by the shared readers. A chapter file opens `CHAPTER 164`, then the chapter title, and ends with the Revisor's
copyright notice and the sentence "current through <date>"."""
from __future__ import annotations

import hashlib
import re
from html.parser import HTMLParser

from src.ingest_common import _decode, _squash
from src.states import UNHANDLED

_HEADING_LINES = 6      # letterhead lines plus a heading that wraps, in an order PDF
_SKIP = {"script", "style", "svg", "noscript", "nav", "form", "button", "iframe"}      # elements with an end tag; `img` has none and carries no text
_BLOCK = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table", "section", "article", "blockquote", "br"}


class _Page(HTMLParser):
    """The text between a page's `h1` and its `footer`, one line per block, list items marked."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self.buf: list[str] = []
        self.skip = 0
        self.on = False
        self.done = False
        self.lists: list[list] = []        # [kind, next number]
        self.indent = ""

    def _flush(self):
        raw = "".join(self.buf).replace("\xa0", " ").replace("\u202f", " ")
        self.buf = []
        text = " ".join(raw.split())
        if text:
            self.lines.append(self.indent + text)
        self.indent = ""

    def handle_starttag(self, tag, attrs):
        if self.done:
            return
        if tag == "footer":
            self._flush()
            self.done = True
            return
        if tag == "h1" and not self.on:
            self.on = True
        if not self.on:
            return
        if tag in _SKIP:
            self.skip += 1
            return
        if tag in ("ol", "ul"):
            self._flush()
            self.lists.append([tag, 1])
        elif tag == "li":
            self._flush()
            if self.lists:
                kind, n = self.lists[-1]
                indent = "  " * (len(self.lists) - 1)
                self.buf.append(f"{n}. " if kind == "ol" else "• ")
                self.indent = indent
                self.lists[-1][1] = n + 1
        elif tag == "td" or tag == "th":
            if self.buf and "".join(self.buf).strip():
                self.buf.append(" | ")
        elif tag in _BLOCK:
            self._flush()

    def handle_endtag(self, tag):
        if self.done or not self.on:
            return
        if tag in _SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if tag in ("ol", "ul"):
            self._flush()
            if self.lists:
                self.lists.pop()
        elif tag in _BLOCK or tag == "li":
            self._flush()

    def handle_data(self, data):
        if self.on and not self.done and not self.skip:
            self.buf.append(data)


def page_to_text(raw: bytes) -> str:
    """A maine.gov (Drupal) page that is itself the instrument. Everything from the page's `h1` to its `footer`,
    one line per paragraph, heading, list item and table row; links, images, menus and forms are not read."""
    page = _decode(raw)
    page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
    parser = _Page()
    parser.feed(page)
    parser._flush()
    if not parser.lines:
        raise ValueError("Maine page has no h1 heading with text after it: the page layout changed")
    return "\n".join(parser.lines) + "\n"


# ---- MaineIT's short-hooked "f" (issue #89) -----------------------------------------------------
#
# Eight MaineIT policy PDFs are Word files saved by Adobe PDF Library. Their Cambria draws the "f" that comes before an
# "i" or an "l" with a second glyph, whose ToUnicode entry is U+FFFD, so pdftotext writes "Of\ufffdice". Proof that the
# glyph is "f", read from the eight PDFs themselves:
#   1. It is the only glyph any of them maps to U+FFFD: code 976 of the embedded Cambria and Cambria-Bold CID fonts and
#      code 980 of Cambria-Italic (system and services acquisition, pages 3 and 30).
#   2. Its outline is that font's "f" with a shorter hook: the same advance width (620, 668, 599 units), left edge,
#      top and foot as the glyph the same font maps to "f"; only the right end of the hook stops sooner (689 for 743,
#      764 for 806, 875 for 936). Both outlines were drawn side by side and looked at.
#   3. All 118 distinct damaged words below were cropped from pages rendered with pdftoppm and read one by one: each
#      prints an "f" at the mark. No mark stands for anything but one "f"; the "i" or "l" after it is in the text layer.
# The proof is about these files, so the mapping applies to them only (sha256 of the PDF): another file, or another
# revision of one of these, is refused until its words are proven again.
LIGATURE_HOLES = {
    "af\ufffdiliated": "affiliated",
    "ApplicationDeploymentCerti\ufffdication": "ApplicationDeploymentCertification", "bene\ufffdit": "benefit",
    "Bene\ufffdits": "Benefits", "Certi\ufffdicate": "Certificate", "certi\ufffdicate": "certificate",
    "Certi\ufffdication": "Certification", "certi\ufffdication": "certification",
    "certi\ufffdications": "certifications", "Certi\ufffdied": "Certified", "clari\ufffdication": "clarification",
    "classi\ufffdication": "classification", "Classi\ufffdication": "Classification",
    "Classi\ufffdications": "Classifications", "classi\ufffdied": "classified", "con\ufffdidential": "confidential",
    "Con\ufffdidential": "Confidential", "con\ufffdidentiality": "confidentiality",
    "Con\ufffdidentiality": "Confidentiality", "con\ufffdigurable": "configurable",
    "con\ufffdiguration": "configuration", "Con\ufffdiguration": "Configuration",
    "Con\ufffdigurationManagementPolicy": "ConfigurationManagementPolicy", "con\ufffdigurations": "configurations",
    "Con\ufffdigurations": "Configurations", "con\ufffdigure": "configure", "con\ufffdigured": "configured",
    "con\ufffdirmed": "confirmed", "con\ufffdirms": "confirms", "Con\ufffdlict": "Conflict",
    "con\ufffdlict": "conflict", "con\ufffdlicts": "conflicts",
    "DataClassi\ufffdicationPolicy": "DataClassificationPolicy", "de\ufffdine": "define", "de\ufffdined": "defined",
    "de\ufffdines": "defines", "de\ufffdining": "defining", "De\ufffdining": "Defining",
    "de\ufffdinition": "definition", "De\ufffdinitions": "Definitions", "de\ufffdinitions": "definitions",
    "ef\ufffdiciency": "efficiency", "ful\ufffdill": "fulfill", "ful\ufffdilling": "fulfilling",
    "ful\ufffdillment": "fulfillment", "ful\ufffdills": "fulfills", "identi\ufffdiable": "identifiable",
    "Identi\ufffdiable": "Identifiable", "Identi\ufffdication": "Identification",
    "identi\ufffdication": "identification", "identi\ufffdied": "identified", "identi\ufffdies": "identifies",
    "inde\ufffdinite": "indefinite", "justi\ufffdication": "justification", "Justi\ufffdication": "Justification",
    "Miscon\ufffdigurations": "Misconfigurations", "modi\ufffdication": "modification",
    "modi\ufffdications": "modifications", "modi\ufffdied": "modified", "noti\ufffdication": "notification",
    "Noti\ufffdications": "Notifications", "noti\ufffdications": "notifications", "noti\ufffdied": "notified",
    "noti\ufffdies": "notifies", "Of\ufffdice": "Office", "of\ufffdice": "office", "Of\ufffdicer": "Officer",
    "of\ufffdicial": "official", "of\ufffdicially": "officially", "of\ufffdicials": "officials",
    "pro\ufffdile": "profile", "quali\ufffdies": "qualifies", "Reclassi\ufffdication": "Reclassification",
    "recon\ufffdiguration": "reconfiguration", "re\ufffdlect": "reflect", "signi\ufffdicant": "significant",
    "signi\ufffdicantly": "significantly", "speci\ufffdic": "specific", "Speci\ufffdic": "Specific",
    "speci\ufffdically": "specifically", "speci\ufffdication": "specification", "speci\ufffdied": "specified",
    "suf\ufffdicient": "sufficient", "Traf\ufffdic": "Traffic", "traf\ufffdic": "traffic",
    "Unclassi\ufffdied": "Unclassified", "veri\ufffdication": "verification", "Veri\ufffdication": "Verification",
    "veri\ufffdied": "verified", "veri\ufffdies": "verifies", "Work\ufffdlow": "Workflow",
    "work\ufffdlow": "workflow", "work\ufffdlows": "workflows", "\ufffdiduciary": "fiduciary",
    "\ufffdield": "field", "\ufffdifteen": "fifteen", "\ufffdile": "file", "\ufffdiles": "files",
    "\ufffdilter": "filter", "\ufffdiltering": "filtering", "\ufffdinal": "final", "\ufffdinancial": "financial",
    "\ufffdindings": "findings", "\ufffdines": "fines", "\ufffdinite": "finite", "\ufffdirewall": "firewall",
    "\ufffdirewalls": "firewalls", "\ufffdirm": "firm", "\ufffdirmware": "firmware", "\ufffdirst": "first",
    "\ufffdiscal": "fiscal", "\ufffdive": "five", "\ufffdlagged": "flagged", "\ufffdlash": "flash",
    "\ufffdlaw": "flaw", "\ufffdlaws": "flaws", "\ufffdloppy": "floppy", "\ufffdlow": "flow",
}

# ---- marks that are not words (issue #89) -------------------------------------------------------

def _without_marks(page):
    """Executive Order 25 FY 20/21, page 3: the scan's recognised-text layer has two U+FFFD on the signature, where the
    rendered page shows only the Governor's pen strokes above her printed name. They stand for no words."""
    return page.replace("\ufffd", "")


_FOOTER = ("STATE OF MAINE / OFFICE OF INFORMATION TECHNOLOGY / NETWORK SERVICES DIVISION\n"
           "TELECOMMUNICATIONS FACILITIES & WIRING SPECIFICATIONS\n")
_HREF = "See the official PDF at this document's source_url.]\n"


def _wiring_page_50(page):
    """Telecom wiring, page 50: three wiring diagrams whose text layer is garbled (U+FFFD and fragments among some
    readable labels). The page draws its headings and footer twice over in the text layer, so they are written here
    once each, as the rendered page prints them, around a note (the owner's ruling on issue #89)."""
    return ("APPENDIX\n"
            "TELECOMMUNICATIONS VOICE AND DATA OUTLET WIRING CONFIGURATION\n"
            "EIA/TIA 568B STANDARD\n"
            "[Wiring diagrams on page 50 of the official PDF are not reproduced: their text layer is garbled. "
            + _HREF + _FOOTER + "REV 7.1-01/2024\nI\n")


def _wiring_page_51(page):
    """Telecom wiring, page 51: the room layout drawing, treated as page 50 is."""
    return ("APPENDIX\n"
            "TYPICAL BUILDING TELECOMMUNICATIONS MDF/IDF ROOM LAYOUT\n"
            "PLAN VIEW (LARGE BUILDING)\n"
            "[Room layout drawing on page 51 of the official PDF is not reproduced: its text layer is garbled. "
            + _HREF + _FOOTER + "REV 7.1--01/2024\nII\n")


def _wiring_page_53(page):
    """Telecom wiring, page 53: the three-rack layout, treated as page 50 is. Its text layer has no U+FFFD, but it doubles
    the headings, splits the labels ("48 -PORT 5E PATC H PA N EL") and lacks some of the switches the page draws."""
    return ("APPENDIX\n"
            "TYPICAL TELECOMMUNICATIONS MDF/IDF (SWITCH ROOM) RACK LAYOUT\n"
            "FOR EXTRA LARGE BUILDING\n"
            "[Rack layout drawing on page 53 of the official PDF is not reproduced: its text layer is garbled. "
            + _HREF + "THREE-RACK LAYOUT (TYP.)\n" + _FOOTER + "REV 7.1--01/2024\nIII\n")


def _wiring_page_54(page):
    """Telecom wiring, page 54: the connectivity diagram, treated as page 50 is. Its text layer has no U+FFFD, but it holds
    only fragments of the labels the page draws."""
    return ("APPENDIX\n"
            "TYPICAL TELECOMMUNICATIONS LOGICAL CONNECTIVITY DIAGRAM\n"
            "[Connectivity diagram on page 54 of the official PDF is not reproduced: its text layer is garbled. "
            + _HREF + _FOOTER + "REV 7.1-01/2024\nIV\n")


_PAGE_FIXES = {        # id -> {page: fix}, each page rendered with pdftoppm and looked at
    "me-eo-25-fy-20-21": {3: _without_marks},
    "me-oit-telecom-wiring": {50: _wiring_page_50, 51: _wiring_page_51, 53: _wiring_page_53,
                              54: _wiring_page_54},
}

# id -> sha256 of the PDF its repair was proven from. `pdf_repairs` picks the repair by the file's bytes and
# `extra_notes` describes it by id, both from this table; a test holds each committed snapshot to its hash.
REPAIRED_PDFS = {
    "me-oit-access-control-users": "e8579fa80efd12562aaa7b4cbdf67c21aae3894f328a5c9a7ff52fcc54f42ac2",
    "me-oit-app-deployment-certification": "e4cad4c7fa23537afebba7871ef5c526373b31d820bbe3c0ee7a800d29e76238",
    "me-oit-genai": "9f4c1bf26542344801354bdda97d814212568ba86f271e946511a839a7da0f30",
    "me-oit-mobile-application": "7a383688057de220d939198e24608e829ab1194dc44ffca3ce8eb6c11e5690a3",
    "me-oit-rules-of-behavior": "22eb28024b9b2de9239eb654c825145f8ca9c1f9d59228c00c1a73d46a08b145",
    "me-oit-sa-system-services-acquisition": "2485dc7fec1907e479e7188dc4bdf82b738dc4a2194fd5d067294e283c21785c",
    "me-oit-vulnerability-scanning": "a4a2ea28c6238e704a2a7d84c80365d8ad8aa639217d306540a541e404f0cd9e",
    "me-oit-waiver": "11b3affaf204e2614eb273c19e98a9e794f8129c4dce9281997ca5c2d72e9cdf",
    "me-eo-25-fy-20-21": "e0ffad84fe88fb2d3613e3ec3264229d57f9ddfa4aa4c6d60f94ca2e4d9fa21e",
    "me-oit-telecom-wiring": "2a75ac6577ef4a7663135106f26f05706a39a1e2eadc741fcb614209f490ba55",
}


# ---- hooks (see src/states/__init__.py) ----------------------------------------

def to_text(raw, fmt, doc_type, slice_, host):
    if fmt == "html" and doc_type in ("policy", "standard", "executive_order"):
        return page_to_text(raw)
    return None


def pdf_repairs(raw):
    sha = hashlib.sha256(raw).hexdigest()
    for sid, proven in REPAIRED_PDFS.items():
        if sha == proven:       # a PDF with no page fixes is one of the eight with the short "f"
            return {"page_fixes": _PAGE_FIXES[sid]} if sid in _PAGE_FIXES else {"ligature_holes": LIGATURE_HOLES}
    return None


def check_identity(src, text, what_is):
    if src["jurisdiction"] != "maine":
        return False
    doc_type = src["doc_type"]
    if doc_type == "statute":
        ch = re.search(r"\bch\.\s*(\d+(?:-[A-Z])?)\b", src["citation"])
        first = text.strip().splitlines()[0].strip() if text.strip() else ""
        if not ch or first != f"CHAPTER {ch.group(1)}":
            raise ValueError(f"{src['id']}: file is not {src['citation']} (it opens {first[:60]!r})")
        return True
    if doc_type == "rule":
        m = re.match(r"(\d\d-\d{3}) C\.M\.R\. ch\. (\d+)$", src["citation"])
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        ok = bool(m) and len(lines) > 1 and lines[0].startswith(m.group(1) + " ") \
            and lines[1].startswith(f"Chapter {m.group(2)}:") and src["title"].upper() in lines[1].upper()
        if not ok:
            raise ValueError(f"{src['id']}: file is not the cited rule {src['citation']} ({src['title']!r})")
        return True
    if doc_type == "executive_order":
        want = src.get("identity_text")
        if not want:
            raise ValueError(f"{src['id']}: an executive order entry needs `identity_text`, the order's own heading")
        # The order's own heading, not a mention: a web page opens with it (first line); a PDF letterhead gives a few
        # lines (office, number, date) and then the heading, which may wrap over two lines.
        lines = [l for l in text.splitlines() if l.strip()]
        head = lines[:1] if src.get("format") == "html" else lines[:_HEADING_LINES]
        if _squash(want) not in _squash(" ".join(head)):
            raise ValueError(f"{src['id']}: document is not the cited order: {want!r} is not in its opening heading")
        return True
    if doc_type in ("policy", "standard") and what_is == "page":
        first = text.strip().splitlines()[0] if text.strip() else ""
        want = src.get("identity_text") or src["title"]
        if first != want:
            raise ValueError(f"{src['id']}: page is not {want!r} (it opens {first[:60]!r})")
        return True
    return False


def notes(src, fmt, text):
    if fmt != "html":
        return None
    return ("Text taken from the page on maine.gov (a Drupal site run by the issuing office): the page's heading, then "
            "everything up to the site footer, one line per paragraph, heading, list item and table row. The site "
            "header, menus, images (a signature or letterhead image is not text), social-media links and footer were "
            "removed, as were the targets of links. Items of a numbered list are numbered 1., 2., ... within their list "
            "(nested lists indented two spaces), as a browser numbers a plain ordered list; the page sets no other "
            "numbering style. Bullets are written as a bullet character. The page prints no revision history.")


_MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
_PRINTED_DATE = (rf"(?:{_MONTH}\s+\d{{1,2}},?\s+\d{{4}}"          # May 29, 2026
                 rf"|\d{{1,2}},?\s+{_MONTH},?\s+\d{{4}}"          # 21 August 2026, 15, July 2025
                 rf"|\d{{1,2}}/\d{{1,2}}/\d{{4}}"                  # 10/17/2025
                 rf"|{_MONTH}\s+\d{{4}})")                        # JANUARY 2024
# The label as the file prints it: `Latest Revision Date:`, `Last Revision Date:`, `Latest Revision:`, `Latest Revision`,
# `Current Revision Date (Version 3.1):`, then the date; trailing prose ("- To update Document Information.") is dropped.
_REVISION = re.compile(rf"^\s*(?:\d+(?:\.\d+)*\.?\s+)?((?:Latest|Last|Current) Revision(?: Date)?(?: \([^)\n]*\))?)\s*:?\s*({_PRINTED_DATE})(?![\w/])", re.M | re.I)
_REVISED = re.compile(rf"^\s*(REVISED)\s+({_PRINTED_DATE})\s*$", re.M | re.I)
_CURRENT = re.compile(r"reflects changes made through the (.+?) of the (\d+\w+) Maine Legislature and is current through\s+(.+?)\s*\.\s+The text is subject", re.S)


def source_version(text, doc_type, fmt):
    """A MaineIT policy PDF prints its revision date in its document information (`Latest Revision Date:`, `Last Revision Date:`,
    `Latest Revision:`, `Current Revision Date (Version n):` or a line `REVISED <Month year>`; the label is kept as printed); a statute chapter's Word file prints the session it reflects and the date it is current through."""
    if doc_type == "statute":
        m = _CURRENT.search(" ".join(text.split()))
        if m:
            session = m.group(1)
            return f"Current through {m.group(3)} ({session} of the {m.group(2)} Maine Legislature)"
        return None
    if doc_type in ("policy", "standard") and fmt == "pdf":
        m = _REVISION.search(text)
        if m:
            return f"{m.group(1)}: {m.group(2)}"
        m = _REVISED.search(text)
        if m:
            return f"{m.group(1)} {m.group(2)}"
    return None


def extra_notes(src, fmt, text, eff, version):
    if src["id"] in REPAIRED_PDFS and src["id"] not in _PAGE_FIXES:
        return (" The PDF's Cambria font draws the f that comes before an i or an l with a glyph it maps to no "
                "character, so pdftotext writes U+FFFD there; each such mark, in words and in printed URLs, is written "
                "as the f the page prints. The letter was proven from the PDF (the glyph's outline and the rendered "
                "pages), not from a dictionary. Nothing else was changed for this.")
    if src["id"] == "me-oit-telecom-wiring":
        return (" The text of the drawings on pages 50, 51, 53 and 54 is replaced by a bracketed note: their text "
                "layer is garbled (U+FFFD on pages 50 and 51; split, missing or fragmentary labels on all four). Each "
                "of these pages' heading, page number "
                "and footer are written once, as the page prints them (the text layer holds them twice over).")
    if src["id"] == "me-eo-25-fy-20-21":
        return (" The PDF is a scan (full-page images); the text here is the recognised-text layer the publisher embedded in "
                "it: two U+FFFD marks on the signature on page 3 were removed, nothing else was corrected and it was not "
                "checked by a person, so it carries recognition errors "
                "(for example 'Govermnent' for 'Government', 'Chieflnformation Officer' for 'Chief Information Officer', and "
                "a stray symbol line) that are not the Governor's words.")
    return ""


def effective_date(text, doc_type):
    return UNHANDLED
