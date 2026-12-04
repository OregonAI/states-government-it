"""#68: `text_source: ocr` marks text read by OCR from a scan. The server serves a frontmatter
field only when `_meta/corpus.yml` lists it under `mcp: extra_document_fields`; the toolkit
ignores the key anywhere else. It once sat under `plugins:` and was silently never served."""
from pathlib import Path

import yaml
from corpus_toolkit.config import load

CONFIG = Path(__file__).resolve().parents[1] / "_meta" / "corpus.yml"


def test_the_server_is_configured_to_serve_text_source():
    assert "text_source" in load(CONFIG).mcp_extra_document_fields


def test_extra_document_fields_is_declared_only_where_the_toolkit_reads_it():
    raw = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert "extra_document_fields" not in raw.get("plugins", {}), (
        "the toolkit reads extra_document_fields only from mcp:")
    assert raw["mcp"]["extra_document_fields"] == ["text_source"]
