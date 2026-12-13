type: Changed

Bump the serving pin to corpus-toolkit v1.41.0. Its keyword leg now extends all-word matches with partial matches, so the expected-documents baseline was re-recorded: keyword leg 57/76 (was 12/76; no cell that passed before fails now), and the eval tests build their no-match and regressed-cell fixtures for the new leg.
