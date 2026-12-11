"""Seam: `src.ingest.ingest`, the flow every state shares, judged with corpus-toolkit's `previous_content_hash`
(v1.40.0/v1.40.1): after a re-fetch, `retrieved` advances only when the bytes changed in the detector's sense,
and the text, both hashes and the document body always describe the same bytes. The network is faked
(httpx.MockTransport) and so is a state's own `snapshot` hook; the bytes are the real Oregon fixtures."""
import re
from pathlib import Path

import pytest
from corpus_toolkit.repo import content_hash, hash_snapshot, parse_frontmatter

from seedutil import make_corpus, make_fetcher
from src import ingest as ing

FIX = Path(__file__).resolve().parent / "fixtures" / "oregon"
OAR = (FIX / "oar-128-050.html").read_bytes()
PDF = (FIX / "eis-memo-cloud.pdf").read_bytes()
OAR_CHANGED = OAR.replace(b"signature", b"signatures", 1)               # a word: the detector hash moves
OAR_MARKUP = OAR.replace(b"<p", b'<p class="z"', 1)                       # markup only: the detector hash holds
SRC = {"id": "or-oar-128-50", "url": "https://example.gov/oar.action", "format": "html",
       "citation": "OAR chapter 128, division 50", "title": "Identity Authentication/Electronic Signatures",
       "doc_type": "rule", "jurisdiction": "oregon", "issuing_body": "DAS, Office of the State CIO",
       "tags": ["digital-services"], "why_relevant": "E-signature guidelines."}
SRC_PDF = {"id": "or-eis-memo-20220812-cloud", "url": "https://example.gov/cloud.pdf", "format": "pdf",
           "citation": "State CIO Memo, 2022-08-12", "title": "Mandatory Cloud Services", "doc_type": "policy",
           "jurisdiction": "oregon", "issuing_body": "Enterprise Information Services",
           "tags": ["cloud-resilience"], "why_relevant": "Cloud strategy."}
LONG_AGO = "2020-01-01"


def put_retrieved(doc: Path, date: str) -> None:
    doc.write_text(re.sub(r"(?m)^retrieved: .*$", f"retrieved: '{date}'", doc.read_text()), encoding="utf-8")


def run(cfg, src, body, refetch=True):
    with make_fetcher(cfg, {src["url"]: (200, body)}) as f:
        return ing.ingest(src, f, refetch, cfg)


def state(cfg, src, out):
    """What a reader sees: (retrieved, source_sha256, body's full text, committed .txt, raw bytes)."""
    fm, body = parse_frontmatter(out)
    full = body.split("## Full text\n", 1)[1].split("\n## Curator notes", 1)[0].strip()
    snap = cfg.snapshot_dir
    return (str(fm["retrieved"]), fm["source_sha256"], full,
            (snap / f"{src['id']}.txt").read_text(encoding="utf-8"), (snap / f"{src['id']}.{src['format']}").read_bytes())


def agree(cfg, src, out):
    """Body, .txt, source_sha256 all describe the raw bytes on disk."""
    retrieved, sha, full, txt, raw = state(cfg, src, out)
    assert full == txt.strip()
    assert sha == hash_snapshot(src["id"], src["format"], cfg.snapshot_dir)
    fmt, text = ing.derive(src, raw)
    assert txt == text, "the committed text is not what the raw bytes derive to"


def ingested_long_ago(tmp_path, src=SRC, body=OAR):
    cfg = make_corpus(tmp_path, [src])
    out = run(cfg, src, body, refetch=False)
    put_retrieved(out, LONG_AGO)
    return cfg, out


# ---- through the Fetcher ----------------------------------------------------------------------------

def test_changed_bytes_advance_retrieved_and_text_hashes_and_body_follow(tmp_path):
    cfg, out = ingested_long_ago(tmp_path)
    old = state(cfg, SRC, out)
    out = run(cfg, SRC, OAR_CHANGED)
    new = state(cfg, SRC, out)
    assert old[0] == LONG_AGO and new[0] != LONG_AGO
    assert new[4] == OAR_CHANGED and new[2] != old[2] and new[1] != old[1]
    assert "signatures" in new[2]
    agree(cfg, SRC, out)


def test_identical_bytes_move_nothing(tmp_path):
    cfg, out = ingested_long_ago(tmp_path)
    before = state(cfg, SRC, out)
    doc_before = out.read_bytes()
    out = run(cfg, SRC, OAR)
    assert state(cfg, SRC, out) == before
    assert out.read_bytes() == doc_before


def test_first_fetch_is_dated_today_and_written(tmp_path):
    cfg = make_corpus(tmp_path, [SRC])
    out = run(cfg, SRC, OAR, refetch=False)
    assert state(cfg, SRC, out)[0] != LONG_AGO
    agree(cfg, SRC, out)


def test_a_markup_only_change_keeps_retrieved_and_the_text_hash_body_and_txt_agree(tmp_path):
    cfg, out = ingested_long_ago(tmp_path)
    before = state(cfg, SRC, out)
    out = run(cfg, SRC, OAR_MARKUP)
    after = state(cfg, SRC, out)
    assert after[0] == LONG_AGO                       # the detector sees no change
    assert after[1] == before[1] and after[2] == before[2] and after[3] == before[3]
    agree(cfg, SRC, out)


def test_markup_only_change_through_the_fetcher_leaves_body_txt_and_hash_describing_the_same_text(tmp_path, monkeypatch):
    """The Fetcher drops the stale .txt when the bytes differ, so a reader that now extracts differently writes
    its text anew; retrieved holds (the detector saw no change) and everything still agrees."""
    cfg, out = ingested_long_ago(tmp_path)
    real = ing.to_text
    monkeypatch.setattr(ing, "to_text", lambda *a, **k: real(*a, **k) + "\n\nA line a new reader prints.")
    out = run(cfg, SRC, OAR_MARKUP)
    retrieved, sha, full, txt, raw = state(cfg, SRC, out)
    assert retrieved == LONG_AGO and "A line a new reader prints" in full
    assert full == txt.strip() and sha == hash_snapshot(SRC["id"], "html", cfg.snapshot_dir)


# ---- a hook that writes the raw file itself and says fresh=True every time --------------------------

@pytest.fixture
def own_hook(monkeypatch):
    """A state `snapshot` hook that writes dest itself and reports True, whatever it wrote."""
    served = {"body": OAR}
    real = ing.states.hook

    def hook(st, name):
        if name == "snapshot":
            def snapshot(src, fetcher, dest, refetch):
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(served["body"])
                return served["body"], True
            return snapshot
        return real(st, name)
    monkeypatch.setattr(ing.states, "hook", hook)
    return served


def test_a_hook_that_always_says_fresh_does_not_advance_retrieved_over_identical_bytes(tmp_path, own_hook):
    cfg, out = ingested_long_ago(tmp_path)
    before = state(cfg, SRC, out)
    out = run(cfg, SRC, OAR)
    assert state(cfg, SRC, out) == before


def test_a_hook_that_wrote_changed_bytes_advances_retrieved_and_everything_follows(tmp_path, own_hook):
    cfg, out = ingested_long_ago(tmp_path)
    own_hook["body"] = OAR_CHANGED
    out = run(cfg, SRC, OAR_CHANGED)
    new = state(cfg, SRC, out)
    assert new[0] != LONG_AGO and "signatures" in new[2]
    agree(cfg, SRC, out)


def test_a_hook_markup_only_change_keeps_retrieved_and_the_body_follows_the_committed_text(tmp_path, own_hook,
                                                                                         monkeypatch):
    """Identical bytes read by a changed reader: the committed .txt stays, the body follows it, so body, .txt
    and `source_sha256` still describe one text; `--check` reports the reader change, as designed."""
    cfg, out = ingested_long_ago(tmp_path)
    before = state(cfg, SRC, out)
    real = ing.to_text
    monkeypatch.setattr(ing, "to_text", lambda *a, **k: real(*a, **k) + "\n\nA line a new reader prints.")
    own_hook["body"] = OAR
    out = run(cfg, SRC, OAR)
    after = state(cfg, SRC, out)
    assert after[0] == LONG_AGO and after[1:4] == before[1:4]
    assert after[2] == after[3].strip() and "A line a new reader prints" not in out.read_text()


def test_a_hook_that_rewrote_the_bytes_in_a_way_the_detector_ignores_is_rederived_and_check_is_green(
        tmp_path, own_hook):
    """Real markup change (a line rewrap), no monkeypatched reader: retrieved holds, the stale .txt is dropped
    (the hook cannot do it), so the text follows the raw file on disk and `ingest --check` stays green."""
    cfg, out = ingested_long_ago(tmp_path)
    rewrapped = OAR.replace(b" signature", b"\nsignature", 1)
    assert content_hash(rewrapped, "html", cfg.volatile_patterns) == content_hash(OAR, "html", cfg.volatile_patterns)
    assert ing.derive(SRC, rewrapped)[1] != ing.derive(SRC, OAR)[1]
    own_hook["body"] = rewrapped
    out = run(cfg, SRC, rewrapped)
    assert state(cfg, SRC, out)[0] == LONG_AGO
    agree(cfg, SRC, out)
    assert ing.check([SRC], cfg) == []


def test_a_hash_only_source_is_judged_from_the_manifest_baseline(tmp_path):
    """No raw file on disk: the entry's recorded sha256 is what was held."""
    pat = ()
    src = dict(SRC, sha256=content_hash(OAR, "html", pat))
    cfg, out = ingested_long_ago(tmp_path, src)
    before = state(cfg, src, out)
    (cfg.snapshot_dir / f"{src['id']}.html").unlink()
    same = state(cfg, src, run(cfg, src, OAR))[:4]
    assert same == before[:4]
    (cfg.snapshot_dir / f"{src['id']}.html").unlink()
    out = run(cfg, src, OAR_CHANGED)
    new = state(cfg, src, out)
    assert new[0] != LONG_AGO and "signatures" in new[2]
    agree(cfg, src, out)


def test_the_file_on_disk_is_held_before_the_manifest_baseline(tmp_path):
    """The detector may have seeded the manifest `sha256` with the new bytes since the last ingest; the raw file
    on disk (what was last committed) is what was held, so the change is still a change."""
    cfg, out = ingested_long_ago(tmp_path)
    src = dict(SRC, sha256=content_hash(OAR_CHANGED, "html", cfg.volatile_patterns))
    out = run(cfg, src, OAR_CHANGED)
    assert state(cfg, src, out)[0] != LONG_AGO
    agree(cfg, src, out)


# ---- a PDF ---------------------------------------------------------------------------------------

def test_a_pdf_re_fetched_unchanged_moves_nothing(tmp_path):
    cfg, out = ingested_long_ago(tmp_path, SRC_PDF, PDF)
    src = SRC_PDF
    before = state(cfg, src, out)
    out = run(cfg, src, PDF)
    assert state(cfg, src, out) == before
    agree(cfg, src, out)


# ---- the value passed is the detector hash, on real committed bytes ---------------------------------

REPO = Path(__file__).resolve().parent.parent


def _committed(fmt):
    import yaml
    for p in sorted((REPO / "_meta" / "sources").glob("*.yml")):
        for s in yaml.safe_load(p.read_text())["sources"]:
            raw = REPO / "_meta" / "snapshots" / f"{s['id']}.{fmt}"
            if (s.get("format") or "html") == fmt and s.get("sha256") and raw.is_file() and not s.get("ocr") \
                    and not s.get("slice") and not s.get("stub") and not s.get("watch_only"):
                yield s, raw


@pytest.mark.parametrize("fmt", ["html", "pdf", "docx"])
def test_the_manifest_hash_of_real_committed_bytes_reads_as_unchanged(fmt, tmp_path):
    """Passing the detector hash (the manifest `sha256`, `Snapshot.content_hash`) gives fresh=False; where
    the text hash differs from it, passing that instead advances `retrieved` on every run."""
    from corpus_toolkit.sources.snapshots import record_snapshot
    cfg = make_corpus(tmp_path, [])
    tried = 0
    for s, raw_path in _committed(fmt):
        raw = raw_path.read_bytes()
        if content_hash(raw, fmt, cfg.volatile_patterns) != s["sha256"]:
            continue                                     # a baseline that is not the detector hash; tests/test_manifest_baselines.py now fails on those
        try:
            _, text = ing.derive(s, raw)
        except ValueError:                               # a source the ingester refuses; any other error is a bug
            continue
        first = record_snapshot(cfg, s["id"], raw, fmt, text, baseline=False)
        again = record_snapshot(cfg, s["id"], raw, fmt, text, baseline=False, previous_content_hash=s["sha256"])
        assert first.content_hash == s["sha256"] and again.fresh is False
        # Second half: where the text hash differs from the detector hash, the wrong one reads as a change. It does
        # NOT apply where they are equal (most html: the text hash IS the detector hash), and this test does not
        # cover sliced, OCR, stub or watch-only sources (excluded in `_committed`).
        if first.sha256 != first.content_hash:
            wrong = record_snapshot(cfg, s["id"], raw, fmt, text, baseline=False, previous_content_hash=first.sha256)
            assert wrong.fresh is True
        tried += 1
        if tried == 3:
            break
    assert tried, f"no committed {fmt} source whose manifest hash matches its bytes"
