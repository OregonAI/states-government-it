"""Seam: the manifest's `sha256` baseline of every source that has a committed raw file. The change detector
(`corpus-detect-changes`) compares that field with `content_hash` of the fetched bytes, so a baseline that is
any other hash (a plain sha256, a typo, a hand-edited value) makes it report the source as changed on every run
(#78). Offline: the raw files are the committed ones, nothing is fetched. This hashes every raw file, so it is
the slow test of the suite (about a minute)."""
from corpus_toolkit import config as config_mod
from corpus_toolkit.repo import content_hash

from src.ingest_common import CONFIG


def test_every_baseline_is_the_detector_hash_of_its_committed_raw_file():
    checked, wrong = 0, []
    for group in config_mod.load_source_manifest_groups(CONFIG):
        for src in group["sources"]:
            fmt = src.get("format") or "html"
            raw = CONFIG.snapshot_dir / f"{src['id']}.{fmt}"
            if not src.get("sha256") or not raw.is_file():
                continue
            checked += 1
            got = content_hash(raw.read_bytes(), fmt, CONFIG.volatile_patterns, watch=src.get("watch"))
            if got != src["sha256"]:
                wrong.append(f"{src['id']}: manifest {src['sha256']}, detector {got}")
    assert checked > 1000, f"only {checked} baselines had a committed raw file; the sweep is not looking"
    assert wrong == []
