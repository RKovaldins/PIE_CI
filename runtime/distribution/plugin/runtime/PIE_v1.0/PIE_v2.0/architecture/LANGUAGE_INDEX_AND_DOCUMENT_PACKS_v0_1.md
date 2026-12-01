# Recoverable language index and Serena document packs

The existing `pie_translate_packet` gateway now joins its typed operation
translation with a separately typed lexical index. Source material comes from
Valodas Kāposti's English/Latin ledgers, operators, gists, mirror candidates and
failure records, plus the earlier natural-language operator-index seed.

The index contains **1,836 senses, 1,684 distinct normalized surfaces, 72 operator
families and 72 cross-language mirrors**. All 945 English and 885 Latin cabbage
senses retain their `SEED` status; the six later English senses retain their own
source statuses. These are operational word-sense candidates. They are not a
complete dictionary, a language model, or a set of newly admitted operations.

## Translation and source recovery

Use the existing gateway, for example:

```json
{"mode":"operation","query":"distinctio","source_domain":"Latin","target_domain":"English"}
```

The ordinary typed-operation verdict can remain `UNRESOLVED_SOURCE`. Its new
`lexical_candidates` contains the actual recorded senses, formal shapes,
operator-family definitions, source path/hash/row bindings and related-language
candidates. A `RELATED_OPERATION` mirror does not become translation equality.
Several meanings of `bound`, for example, remain separate senses.

Document mode adds `language_lattice`: occurrences keep the original text spans,
overlapping candidate senses, source bindings and explicit output limits.
No lexical occurrence establishes arbitrary sentence entailment or execution
authority. Quotation, negation and unbound syntax cannot be erased by a keyword
hit. General sentence-to-contract construction remains a further operation.

Normalization uses NFC and case folding, preserving diacritics. `mācīties` no
longer normalizes to `mcties`; decomposed equivalent Unicode has the same lookup
key while the original source positions survive.

`tools/pie_language_index_v0_1.py::recover_record(index_path, sense_id)` checks
the index and corpus hashes and recovers the complete original source row.
The actual rows are archived alongside the index. Original parent paths are
not executable fallback locations. `build_language_index_v0_1.py --ledger PATH`
rebuilds from either the original ledger or its archived copy.

## PDF and Word through the existing custom Serena

The guarded shared HTTP service at `127.0.0.1:9121/mcp` gains read-only document
packs, loaded from `Fin/tools/serena_singleton/document_packs.json`. They wrap
the existing tool application **inside its original task executor**, preserving
the worker timeout, ownership and exact-target guards. They do not start another
Serena or pretend that binary documents are editable Python/Markdown sources.
Python/Markdown LSPs and the shared project remain unchanged. JSON stays disabled.

Use ordinary `get_symbols_overview`, `find_symbol` or `search_for_pattern` with
an exact PDF/DOCX path, or a bounded directory cone. For example, overview a PDF,
then find `Page 1` with `include_body: true`, or search an exact document for
`Valere`. Results contain source SHA-256 and original page/OOXML anchors.

- PDF: pages and extracted text; equation-like lines are labelled extraction
  candidates, not formally parsed formulas. Empty/scanned pages explicitly retain
  `NO_EXTRACTABLE_TEXT`. Text extraction does not establish visual or math fidelity.
- Word `.docx`/`.docm`: paragraphs, heading styles, tables, headers/footers and
  note/comment parts. Equations retain their OOXML as well as searchable runs.
  Paragraph/part coordinates are stable independently of renderer pagination.
- Legacy `.doc`: `CONVERSION_REQUIRED`; it is not silently read as empty text.
- Corrupt/encrypted/oversized inputs and output limits have explicit outcomes.
  Cache identities follow the actual bytes; an old filename cannot hide a change.
- Document editing is refused by this retrieval pack; use a document editor.

## Update and repeat

`tools/install_language_document_update_v0_1.py` uses the existing
`install_calibration_update_v0_1.py` selected-overlay installer: parent checks,
backups, registry regeneration, byte verification, manifest successor and rollback.
It can copy the packs into an explicitly bound existing Serena singleton and
reload only the verified child of its current supervisor. It does not rewrite
host configuration, erase caches/history, or create another server.

The pinned dependency is `pypdf==6.4.1` in Serena's own environment. Word uses
Python's ZIP/XML libraries. After deployment verify **actual MCP calls**, not
only an HTTP listener. Long-lived predecessor MCP proxy processes need one
reconnect; successor proxies detect translator-source changes before cache reuse.

`build_plugin_bundle_v0_1.py` includes this runtime closure on full rebuilds.
`build_language_document_update_archive_v0_1.py` also produces a small installable
overlay with hashes, retained corpus and optional offline wheel. It avoids copying
the 1.4 GB base, model weights, receiver secrets or mutable runtime state.

Regression commands:

```text
python PIE_v2.0/Fin/tests/test_language_index_v0_1.py
SERENA_PYTHON PIE_v2.0/Fin/tools/serena_singleton/test_document_packs.py
SERENA_PYTHON PIE_v2.0/Fin/tools/serena_singleton/test_serena_runtime_guard.py
python PIE_v2.0/tests/test_pie_universal_translation_v0_1.py
```
