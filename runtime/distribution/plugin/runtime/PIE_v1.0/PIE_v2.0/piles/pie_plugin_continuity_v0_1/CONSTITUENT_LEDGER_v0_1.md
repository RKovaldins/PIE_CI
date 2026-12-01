# Constituent Ledger — PIE Plugin Continuity

| Seat | Role | Files | Aggregate SHA-256 |
|---|---|---:|---|
| \(K_t\) | core legality and invariant intake | 24 | `d4491627e633b011fa99368b5c9acfb3b02ecb34f13ef0dfd147fd841af49e2f` |
| \(\mathcal O_t\) | operator ownership and transforms | 15 | `50e40b699fc36aaa7e292806d62d994610dea43ccbf4b4fcae160928b31da5b8` |
| \(\mathcal T_t\) | executable tool surfaces | 146 | `249b6018771f9dd860df497152adcd7d0d18fede5cde4d59f28e575cf6872174` |
| \(\mathcal A_t\) | ordered orchestration and monitoring | 49 | `74dd881b7681d98444a6bf668d2dd4c33eb184165cbc76dbb2f4c2f8420bcd6a` |
| \(Q_t\) | LLM prison array and warden | 29 | `b1ac8d24d80b4d9c3081b40e2383f33ecfe19729130939e2ce4c9b3b48ecea30` |
| \(\Xi_t\) | receipt and lineage storage | 10 | `9052c7d7c38c2a507c4d5a20412882af16065bdff127ec20eec76680f527b47d` |

There are 273 seat memberships over 271 distinct paths. Two files lawfully
occupy both \(Q_t\) and \(\Xi_t\): `dual_qwen_lineage.py` and
`guard_memory.py`. The pile does not force the seats to be disjoint.

The large runtime body is referenced through indexes rather than copied into
the pile: 24,113 development-assistant run files and 25,033 Fin run files were
present at intake. Raw receipts are opened only when a named witness cannot be
recovered from the compact indexes.

The pile now carries a separate \(\Xi_t\) replay index under
`solver_replays/`.  Revisions 2 and 3 have complete item-50 payloads; revision
1 retains only its observed event and model digest because its body was not
available.  These pile-generated witnesses do not alter the original ten-file
\(\Xi_t\) source inventory or its aggregate hash.  Automatic replay capture
remains absent.

