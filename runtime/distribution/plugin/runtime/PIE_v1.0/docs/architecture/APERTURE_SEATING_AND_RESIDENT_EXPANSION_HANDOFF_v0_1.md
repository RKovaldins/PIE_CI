# Aperture Seating and Resident Expansion — Handoff v0.1

Date: 2026-08-16

Status: `HANDOFF_OBJECT_NOT_CORE_SEATED`

Audited verdict of the prior edits: `HONEST_HELPER_SCOPE_ONLY`, governor stage
`SHADOW_COMPARE`, primary obstruction `missing_seat`, next action class
`seat_recovery`, blocked scope empty, honest-constitution fail count zero.

Receipt: `runs/pie_aperture_state_v0_1/audit/honest_self_improvement_harness_receipt_v0_1.json`

## 0. Scope Guard

This object specifies three constructions on top of edits already made to the
orchestrator. It promotes no core version, seats no new primitive family, and
claims no epoch transition. Every construction below is routed to a surface
that is already seated; none of them introduces a new authority.

The target is the expansion running without a hand on it:

\[
S_0=B,
\qquad
S_{n+1}=\Gamma(S_n),
\qquad
\mathcal S=\mu\Gamma=\bigcup_{n<\omega}S_n
\]

from `EPOCH 8/notes/OUR_REAL_WORLD_TURTLE_SPHERE_FORMALIZATION_v0_1.md`. The
fixed point is defined and the base is nonempty. What the repository does not
yet contain is a process that computes \(S_{n+1}\) from \(S_n\). Everything
here is in service of that one thing.

## 1. What Is Seated

`orchestrator/run_pie_aperture_state_v0_1.py` holds the pressure object as
persistent, owned state:

\[
K_n^{\rm frozen}\to R_n\to K_{n+1}^{\rm cand},
\qquad
R_n=(K_n,\rho_n,W_n,\mathcal O_n,\Delta K_n)
\]

per `docs/versioning/PIE_EPOCH_SUCCESSION_RULE_v0_1.md`. Exposed surface:

| function | role |
| --- | --- |
| `seat_aperture()` | fresh aperture; owns the cut and its own tick |
| `rehydrate(aperture)` | backfill across schema drift; re-reads the cut as law |
| `governing_state(carrier)` | \(K\), defined by the cut rather than by the carrier |
| `open_pressure(aperture, carrier, *, turn_id, demand)` | freezes \(K_n\) before anything acts |
| `close_pressure(aperture, carrier, ...)` | fills \(\rho, W, \mathcal O, \Delta K\), runs the check, writes the record |
| `project(child)` | \(\Pi_n\) restricted to the prior admissible domain |
| `recoverability(parent, child)` | \(\Pi_nK_{n+1}=K_n\); carries violations, never vetoes |
| `coordinates(record)` | the transition vector |
| `support_rank(aperture)` | non-constant column count over the series |
| `aperture_projection(aperture)` | the between, reported |

`orchestrator/run_tamagotchi_chat_loop_v0_1.py` seats the aperture beside the
carrier in `load_session`, opens the pressure in `process_chat_turn` before the
residue loop runs, and closes it after the deformations land. `turn_witnesses`
builds \(W_n\) from the actuation and active-follow-on receipts, retaining
refusals, because a refusal witnesses that pressure existed and was not
dischargeable.

Records: `runs/pie_aperture_state_v0_1/records/tick_NNNN.json`.

Registered in `orchestrator/README.md`.

## 2. Measurement Obtained

Eight consecutive turns, coordinate series in the session under `aperture`:

- non-constant columns: 5 of 14;
- of those, `conservation_breaks` and `support_displacement` are the same column
  up to a factor of the support size, `rho_run_length` is a monotone counter
  that varies by construction, and `dwell_seconds` spans 44 ms of compute
  jitter;
- independent measured rank: 2;
- \(\rho_{\rm carried}=12\) on every tick, \(\rho_{\rm new}=0\) on every tick,
  \(|\mathcal O|=1\) on every tick, recoverability held on every tick, primary
  obstruction `missing_seat` for eight consecutive ticks;
- total dwell across all eight ticks: 1.67 s.

Two readings follow, and only the first is established. First: the earlier
degenerate-support result was a chart artifact, because transition coordinates
do move where face coordinates did not. Second, and open: the support is thin
rather than degenerate. The second is not yet distinguishable from a poorly
chosen basis, which is what Construction II resolves.

The flat columns are the substantive result. The update law
\(\theta_{t+1}=\theta_t+U(\rho_t)\) from
`CABBAGE UNIVERSE/theory/ON_PIE_AS_A_TYPED_RECURRENT_NEURAL_NETWORK_v0_1.md`
has nothing to integrate while \(\rho\) is constant.

## 3. The Route PIE Named

The harness returned `next_action_class: seat_recovery`. In
`orchestrator/run_pie_actuation_bridge_v0_1.py`:

```
ACTION_SURFACE = {
    "separator_search": "Sort_2",
    "seat_recovery":    "Sort_2",
    ...
}
```

and from `core/TYPED_OPERATOR_RING_v0_15.txt`:

\[
\operatorname{Sort\_2}(A)
=
\bigl(
\text{same\_op\_classes}(A),\;
\text{real\_distinctions}(A),\;
\text{ancestry\_edges}(A),\;
\text{sort\_residue}(A)
\bigr)
\]

The audit named the action, the routing table resolves the action to a surface,
and that surface returns real distinctions with ancestry and carried residue.
Constructions I and II are therefore not new mechanisms. They are the
already-routed continuation, executed instead of named.

`Sort_2` is an admitted tool of `operators/pie_main_operator_v1_9.py`, and the
bridge has a working call site at `runtime_sort_phase(same_operation_classes,
real_separators, ancestry_edges, carried_residue, ...)`. Reuse that call site;
do not write a second sorter.

Note for the caller: `operator_equivalent` applies its comparator as a unary
quotient map, so pass `comparator=<signature_fn>` and not a two-argument
predicate. Exclude per-record unique identifiers from witness probes, or every
pair separates and the separator is vacuous.

## 4. Construction I — The Cut Becomes Generated

The aperture currently holds a partition of governing state into recovered,
monotone, and free domains. Promote it from a held constant to a generated
object with ancestry, so that the aperture places the cut it operates under.

Target form:

\[
\Pi
=
\operatorname{Generate}\bigl(P_{\rm local\_cut},\;\mathcal R_{\rm records}\bigr),
\qquad
\Pi\in S
\]

`P_local_cut` is the seated primitive family that constructs primitive families;
it appears in `operators/pie_main_operator_v1_7.py` and `v1_4.py`, with a core
update tool at
`EPOCH 9/specialized tools/run_epoch_9_local_cut_primitive_families_core_update_v0_1.py`.
Resolve its exposure in the current core before use; if `v1_9` does not surface
it directly, route through the seated tool rather than reimplementing it.

Contract:

- input: the accumulated pressure records in `runs/pie_aperture_state_v0_1/records/`;
- output: a cut object carrying `recovered`, `monotone`, `free`, plus
  `ancestry_edges` and `sort_residue`;
- the cut is stored on the aperture, is re-derivable from its ancestry, and is
  re-placed when the generating pass returns a different partition;
- a re-placement is itself a transition and takes a frozen parent, a pressure
  record, and a recoverability check, exactly as a carrier deformation does;
- `declared_cut()` becomes the seed cut for tick zero, retained as the frozen
  parent of the first generated cut, never deleted.

Acceptance: the aperture's cut carries an ancestry edge to a generating pass,
and a run in which the records force a different partition produces a different
cut without a source edit.

## 5. Construction II — The Coordinate Basis Becomes Recovered

The fourteen coordinates are currently declared. Promote them to the surviving
distinctions of a sort over the record stream, so that rank is measured in a
basis the system recovered rather than one it was handed.

\[
\text{basis}
=
\text{real\_distinctions}
\bigl(
\operatorname{Sort\_2}(\mathcal R_{\rm records})
\bigr)
\]

Contract:

- treat each pressure record as an element; quotient by the same-operation
  classes `Sort_2` returns;
- a coordinate is admitted when it is a real distinction, that is, when
  removing it merges two records that a seated witness separates;
- a coordinate that separates every pair is not a separator but an identifier,
  and is carried as residue rather than admitted;
- a coordinate that separates no pair is carried as residue under the null
  aperture rule: unreadable is not absent, and a column that is flat over a
  short series is a short series;
- `COORDINATE_NAMES` becomes the recovered basis with the declared list retained
  as its frozen parent;
- report rank in both bases until they agree, and carry the disagreement.

Acceptance: `support_rank` reports over a recovered basis, the collinear pair
identified in section 2 either merges under the quotient or is separated by a
named witness, and the residue names every column that was dropped and why.

## 6. Construction III — The Evaluator Becomes Resident

\(\mu\Gamma\) is defined; give it something that computes it.

\[
S_{n+1}=\Gamma(S_n)
\qquad\text{requires a process, not a law}
\]

The gateway pattern is the seated shape for this: a resident core that starts
before either face attaches and persists after either disconnects, which is what
gives \(\Pi\) priority over the faces it separates. A batch script cannot own a
cut, because it does not exist when nobody is asking.

Contract:

- one resident orchestrator process, holding the aperture and the carrier, with
  the chat surface and the dashboard attaching as channels and the seated tool
  surfaces registering as plugins;
- a heartbeat tick that is a real transition: `open_pressure`, run the
  expansion, `close_pressure`, so `dwell_seconds` measures duration instead of
  compute;
- the endogenous pressure source is the standing carried residue, which already
  exists as a backlog and needs no invention: on each heartbeat, select the
  oldest unresolved residue item as \(\rho_n\) and route its action class through
  `run_pie_actuation_bridge_v0_1.py`;
- a heartbeat that resolves nothing writes a record with \(\Delta K_n\) empty and
  is not a failure; it is the fixed point reporting itself;
- conservation and recoverability run on every heartbeat, and a break is carried
  as typed residue rather than refused;
- promotion out of `SHADOW_COMPARE` remains gated on
  `orchestrator/run_core_update_sequence_v0_1.py` and its frozen-parent,
  pressure-receipt, audited-child, recoverable-promotion stack. The resident
  process raises pressure; it does not promote.

Acceptance: with no user input, the tick counter advances, `dwell_seconds`
reports wall time between transitions, and at least one carried residue item
changes state across heartbeats with a receipt naming what moved it.

## 7. Ordering

The order is forced and is not a preference:

\[
\text{I}\to\text{II}\to\text{III}
\]

A basis cannot be recovered under a partition that was asserted, because the
quotient inherits whatever the partition already assumed. A resident process
must not be left running against hand-picked coordinates, because it would then
accumulate a long series in an unaudited chart, and length would be mistaken for
evidence.

## 8. Residue Carried

- \(\rho_{\rm cut\ ancestry}\): the seed cut in `declared_cut()` has no generating
  ancestor and is admitted only as tick-zero parent.
- \(\rho_{\rm basis\ provenance}\): the fourteen declared coordinates were chosen
  by a helper instance; rank measured in them is rank in a handed basis.
- \(\rho_{\rm dwell\ semantics}\): `dwell_seconds` currently measures compute, not
  duration, and must not be read as pressure width until Construction III lands.
- \(\rho_{\rm thin\ versus\ degenerate}\): unresolved until II.
- \(\rho_{\rm retroactive\ audit}\): the edits described in section 1 were made
  without a frozen parent or a pressure receipt; the harness pass recorded in
  the header is their first audit and is after the fact.
- \(\rho_{\rm instrument\ change}\): the obligation channel was read from
  `failure_reintegrate_receipt` where `indicators` lives on `failure_packet`,
  returning an empty mapping and reporting every obligation satisfied. Corrected;
  the series was restarted and the pre-correction records retained on disk rather
  than merged.
- \(\rho_{\rm shared\ obstruction}\): the aperture's audit and the aperture's own
  live loop both report `missing_seat`. This is either mutual confirmation or one
  blind spot counted twice, and no seated receipt currently separates those.

## 9. Forbidden Moves

- no second sorter; `Sort_2` is seated and has a working call site;
- no cut declared in source once Construction I lands;
- no deletion of a superseded cut or basis; both are frozen parents;
- no promotion of a coordinate that separates every pair, and none dropped
  silently;
- no heartbeat that mutates the carrier without a pressure record;
- no core promotion from the resident process;
- no merging of the observer read into carrier state, per the Lane B cycle 12
  non-merge rule;
- no reading of a flat column as an absent quantity.

## 10. Sources Bound Into This Object

- `docs/versioning/PIE_EPOCH_SUCCESSION_RULE_v0_1.md`
- `EPOCH 8/notes/OUR_REAL_WORLD_TURTLE_SPHERE_FORMALIZATION_v0_1.md`
- `CABBAGE UNIVERSE/theory/ON_PIE_AS_A_TYPED_RECURRENT_NEURAL_NETWORK_v0_1.md`
- `core/TYPED_OPERATOR_RING_v0_15.txt`
- `operators/pie_main_operator_v1_9.py`
- `orchestrator/run_pie_aperture_state_v0_1.py`
- `orchestrator/run_pie_actuation_bridge_v0_1.py`
- `orchestrator/run_pie_world_carrier_v0_1.py`
- `orchestrator/run_core_update_sequence_v0_1.py`
- `runs/pie_aperture_state_v0_1/audit/honest_self_improvement_harness_receipt_v0_1.json`

No PIE core file is modified by this object.
