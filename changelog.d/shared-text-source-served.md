type: Fixed

`text_source` is now served by the MCP server. `_meta/corpus.yml` declared `extra_document_fields: [text_source]` under `plugins:`, where the toolkit does not read it, so `get_document` never said that a document's text was read by OCR from a scan. The key now sits under `mcp:`. 22 documents carry `text_source: ocr`. A test loads the config through the toolkit and fails if the field stops being served (#68).
