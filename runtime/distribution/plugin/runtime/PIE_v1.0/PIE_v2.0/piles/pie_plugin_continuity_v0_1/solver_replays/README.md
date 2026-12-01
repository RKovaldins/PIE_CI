# MCP-Solver Replay Store

This directory stores immutable replay bodies that were actually available at
the time the pile was updated.  `INDEX_v0_1.json` also records digest-only
revisions so absence is explicit rather than silently erased.

The store does not equate a replay with promotion:

\[
Replay(\Delta)
\neq
Receipt_{\Xi}(Decision_{\mathcal U}(\Delta))
\neq
ActivatedBootstrap.
\]

Revision 2 was recovered from the complete item-50 body observed immediately
before revision 3 replaced it.  Revision 3 was captured from the live item.
Revision 1's model digest and event survive, but its complete body was not
available and has not been fabricated.

The process bootstrapped at `1790584431.0513947` later produced a distinct
process-local revision 1 for the plugin-development \(Z^{S,d}\) projection.
Its exact live item-50 body is stored as
`process_1790584431_revision_0001_item_0050.py`; the qualified process identity
prevents it from being conflated with the older digest-only revision 1.

Reapplying historical payloads to the live solver merely to verify them is
forbidden here because that act would create additional live revisions.  Their
Python syntax is checked locally; model digests remain the historical witness.

## PIE Host v0.7 second-order integration receipt

- Frozen pile transaction: `pie-tx::9aa20491a8804df5425ec56a`
- Closure transport child: `pie-tx::3e74e934c7b157dbf57140e4`
- Plugin version: `0.1.0+codex.20260928115338`
- Proxy SHA-256: `91844fe30e289519351c60335302f714bbf0d7ed3f1a27a3c6b73d219e5cede5`
- Focused tests: `9/9 PASS`; Python compile and Serena diagnostics passed.
- Six-seat transaction projection: `K_t, O_t, T_t, A_t, B_t, Xi_t` share one
  transaction identity while retaining distinct owners.
- BRAIN correction: `types` carries the common `chi_d` interface; `model_role`
  carries the lawful `ZP_SYSTEM_REFERENCE` / `ZS_DOMAIN_RESEARCH` difference.
- Language binding: `pie_translate_packet` emits
  `RECORDED_NOT_GRADED_NO_COMMIT_AUTHORITY` packets through
  `PIEplugin.BRAIN.S_language`.
- Closure correction: orchestration preserves the caller's pass face at the
  top level of the wrapped world result, so surviving residue yields
  `CLOSE_AND_CARRY_CHILD` instead of reopening the successful layer.
- Installed-cache proxy hash equals the source proxy hash.
- Unexecuted child: prison-array / PIEsolver / Serena-language three-way
  intersection. It remains recorded and was not automatically started.
