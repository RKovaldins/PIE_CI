# Orchestrator Contracts

Future orchestration manifests, task routing, and seed/reseed control live here.

## Current surfaces

- `run_core_update_sequence_v0_1.py`
  - seats the frozen-parent -> residue -> minimal-change -> audit -> promotion stack.
- `run_pie_self_sort_v0_1.py` ... `run_pie_self_sort_v0_5.py`
  - orchestrated self-sort and repository relocation passes.
- `run_operational_demand_translation_v0_1.py`
  - front-door adapter:
    \[
    \text{ordinary language}
    \to
    \text{finite seat grammar}
    \to
    \text{Cycle 0010 input obligations}
    \to
    \rho_{\rm lang}
    \to
    \text{FailureReintegrate}
    \]
  - this inherits the `RISK ANALYSIS` invariant-derived input mechanism rather than creating a second translator.
- `run_pie_request_aperture_v0_1.py`
  - instantiates the seated self-projection primitive once per user demand:
    \[
    \mathsf P_u
    =
    \operatorname{Instantiate}
    \left(
    \mathsf P_{\rm self};
    \operatorname{Translate}(u)
    \right)
    \]
  - preserves `generic_operational_demand_intake` as the parent plan while giving
    each request its own aperture id, generated cut, three signed faces, local
    seat ancestry, and closure subject.
  - the Tamagotchi chat, Lane A, and Lane B consume the same request aperture;
    `Close_one` refuses a mismatched request/floor binding.
- `run_pie_actuation_bridge_v0_1.py`
  - closes the actuation transition:
    \[
    A_t^{\rm known\text{-}needed}
    \to
    A_t^{\rm executed}
    \to
    R_t
    \to
    \text{demand}_{t+1}
    \]
  - `FailureReintegrate` already emits `next_action_class`; nothing consumed it, so the
    class was written into the receipt and dropped.
  - routing is resolved by running the seated `tools/run_main_*_tool_v0_*.py` surface
    emitters and reading their declared `authoritative_scripts`. No primitive is
    defined here.
  - `Sort_2` runs over the action classes before any dispatch, so the routing table is
    an audited quotient with real separators, ancestry edges, and residue preserved.
  - surfaces whose authoritative script is `operators/pie_main_operator_v1_9.py` execute
    inline on the ring; the rest return a dispatch request naming the exact seated
    script, so an unexecuted class is a named seat rather than a silent skip.
  - `python orchestrator/run_pie_actuation_bridge_v0_1.py --list-surfaces` prints the
    resolved routing table.
- `run_pie_world_carrier_v0_1.py`
  - seats the tamagotchi as the shared world carrier \(F\) under the Epoch 6 floor law:
    \[
    \text{no floor}\to\text{pictures only},
    \qquad
    \text{floor}\to\text{glyphs become operators on shared support}
    \]
  - the carrier is inherited from an admitted pack in
    `CABBAGE UNIVERSE/tamagotchi/exports/playable_world_catalog_v0_1/`, never declared here,
    so the floor descends from something that already closed.
  - roles: carrier is the tamagotchi world, observer is the user, PIE operates between them.
    `observer_read` returns \(E_{\rm obs}\) as its own object and is never written back into
    carrier state, per the Lane B cycle 12 non-merge rule.
  - the chat loop binds the demand to the carrier instead of rendering a metric line beside
    it, and admitted actions deform the same support successively across turns.
  - conservation is checked on every deformation; a break is carried as typed residue rather
    than refused, and a heal that restores the count still carries
    `healed_cell_identity_not_recovered`.
- `run_pie_aperture_state_v0_1.py`
  - seats the pressure object as owned, persistent state:
    \[
    K_n^{\rm frozen}
    \to
    R_n
    \to
    K_{n+1}^{\rm cand},
    \qquad
    R_n=(K_n,\rho_n,W_n,\mathcal O_n,\Delta K_n)
    \]
  - the epoch succession rule already typed this transition; nothing held \(R_n\)
    as an object, so a turn computed the pressure, recorded *that* pressure
    happened, and exited. The middle had no duration and no coordinates.
  - this is why higher-order interrogation charted degenerate: \(K_n\) and
    \(K_{n+1}\) are both faces, and \(R_n\) read null in face coordinates
    because in that chart it is null.
  - the cut is declared here rather than on either face, which is what makes it
    an aperture instead of a log line:
    \[
    \text{RECOVERED}\ (\Pi_nK_{n+1}=K_n),
    \qquad
    \text{MONOTONE},
    \qquad
    \text{FREE}
    \]
  - recoverability breaks are carried as typed residue, never refused, per the
    carrier's own conservation rule. The aperture names a violation; it does
    not veto a transition.
  - every emitted coordinate is a property of the transition. If a quantity is
    computable from \(K_n\) alone or \(K_{n+1}\) alone it belongs to a face and
    is not charted.
  - `dwell_seconds` is \(t\). It currently measures the turn's own compute time,
    because nothing runs between turns; under a resident process it becomes
    real duration.
  - `python orchestrator/run_pie_aperture_state_v0_1.py` prints the seated
    series and its support rank.
- `pie_active_instantiation_common_v0_1.py`
  - active follow-on layer:
    \[
    \text{action class}
    \to
    \text{authoritative script selection}
    \to
    \text{real downstream execution}
    \to
    \text{returned receipt pressure}
    \]
  - separator pressure executes the offline intake lane instead of stopping at a label.
- `run_pie_active_instantiation_v0_1.py`
  - standalone active loop:
    \[
    \operatorname{TranslateDemand}
    \to
    \operatorname{FailureReintegrate}
    \to
    \operatorname{ActuationBridge}
    \to
    \operatorname{ActiveFollowOn}
    \to
    \text{next pass}
    \]
  - this is the explicit receipt-producing surface for ?do not just name the tool; run it.?

## Dual-Lane Pre-Reply Collision

- run_pie_dual_lane_pre_reply_cycle_v0_1.py preserves two independent parents before comparison:
  [
  (A,B)_{m independent}
  	o
  operatorname{Compare}_{m pre}
  	o
  H^{(2)}_{AB}
  	o
  (Bmid A)_{m compiled successor}
  ]
- Lane B's uniform branch weights are exploration scheduling weights, not a seated maximum-entropy law.
- Constrained MaxEnt and martingale heredity compile only after the Hessian admission packet supplies a declared observable, Lane A target, full shared interface, and matched second-order response.
- Spread normalization and log-sum-exp stabilization are built into the conditional compiler.

## Epoch 13 Live-State Ancestry

- run_tamagotchi_chat_loop_v0_1.py writes each resident state as an immutable generated child:
  [
  K_n
  	o
  K_{n+1},
  qquad
  Pi_n K_{n+1}=K_n
  ]
- EPOCH_13_CHAT_SURFACE_LIVE_STATE_v0_1.json is a latest-pointer manifest.
- Immutable children live under EPOCH 13/exports/live_state_generations/.
- Each child carries parent path and parent content hash.
- run_epoch_13_live_state_ancestry_audit_v0_1.py replays the complete chain and verifies contiguous generations, parent projection, parent hashes, and the manifest.
