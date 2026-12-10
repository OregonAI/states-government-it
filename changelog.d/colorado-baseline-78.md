type: Fixed

Colorado `co-crs-24-71-3-117`: the manifest `sha256` was the plain sha256 of the raw file, not the change detector's `content_hash`, so the detector reported the source as changed on every run. The line now holds the detector hash (the value the six older title-24 entries cut from the same page already hold). A new test, `tests/test_manifest_baselines.py`, fails when any baseline with a committed raw file differs from the detector's hash of that file; it found this entry as the only one of 2,303. No document text or snapshot changed.
