"""Seam: the manifest's `sha256` baseline of every non-stub source. The change detector
(`corpus-detect-changes`) compares that field with `content_hash` of the fetched bytes, so a baseline that is
any other hash (a plain sha256, a typo, a hand-edited value) makes it report the source as changed on every run
(#78). Offline: the raw files are the committed ones, nothing is fetched. This hashes every raw file, so it is
the slow test of the suite (about a minute)."""
from corpus_toolkit import config as config_mod
from corpus_toolkit.repo import content_hash

from src.ingest_common import CONFIG


def test_every_baseline_is_the_detector_hash_of_its_committed_raw_file():
    """Every entry with a baseline that is not a `stub: true` must be checked: a missing raw file fails, and so
    does any skip inside the loop, so a skip rule cannot silently drop a whole kind of entry."""
    expected, checked, wrong = [], [], []
    for group in config_mod.load_source_manifest_groups(CONFIG):
        for src in group["sources"]:
            if not src.get("sha256") or src.get("stub") is True:
                continue                  # unseeded (no baseline), or a stub (no committed raw bytes)
            expected.append(src["id"])
            fmt = src["format"]           # check_seed_list requires `format` on every entry: no url inference
            raw = CONFIG.snapshot_dir / f"{src['id']}.{fmt}"
            if not raw.is_file():
                continue
            checked.append(src["id"])
            got = content_hash(raw.read_bytes(), fmt, CONFIG.volatile_patterns, watch=src.get("watch"))
            if got != src["sha256"]:
                wrong.append(f"{src['id']}: manifest {src['sha256']}, detector {got}")
    unchecked = sorted(set(expected) - set(checked))
    assert unchecked == [], f"{len(unchecked)} baselines (not stubs) were not checked, first: {unchecked[:5]}"
    assert wrong == []
