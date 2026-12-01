# PIE plugin state model — Zp / sys / domain, update, sharing, corruption

**Status:** `FIRST_ORDER_SPECIFICATION` · Lane B · not realized · wants a receipt
**Order gate:** obeys `E_two_order_gate: SPECIFY_BEFORE_REALIZE` — this freezes the spec; it does not build the plugin.
**Scope:** the runtime state of the PIE plugin (tamagotchi-style), how a core update mutates it, how two clients (Codex, Claude) share it, and what keeps a client — specifically a fallible one — from corrupting it.

Grounded in:
- `core/geometric_generator_binding_v0_1.json` — rank-1 core (`M=vvᵀ`, spectrum `(61,0)`, `det=0`, `F²+I²=D²`), `I_X=[Π,[Π,X]]`, involution `J(k)=11−k`, contraction closure, `finite_residue: closure does not require ρ=0`.
- `runs/projective_genesis_cascade_v0_1/…` — reduced blocks rank-1 at every k; `ζ = √(ρ̂_A+ρ̂_B) = √2`; `Z_50item` = the promoted 50-item Z3 bootstrap (`pie_v1_z3_items_v0_2.json`).
- `piles/pie_plugin_continuity_v0_1/PILE_SPEC_v0_1.json` — the update operator `𝒰`, `CoherentCommit(τ)`, `UsefulData ⟺ CoreUpdateNeed`, six seats `{K,O,T,A,Q,Ξ}`, `NullBeforeHessian`, forbidden same-tick self-audit.
- EPOCH 7 turtle: `[C]∼ = {x : I(x)=I₀}`, `I(Tx)=I(x)`, `∃z: I(z)≠I₀` (preserved criterion + allowed variation + boundary).

---

## 1. State

The plugin state is one base point plus two overlays:

```
State_t = ( Zp_t , Zsolver_t ; Zsys_t , Zdomain_t )   with carried residue ρ_t
```

- `Zp` — the PIE core state.
- `Zsolver` — the 50-item Z3 bootstrap (`Z_50item`).
- `(Zp, Zsolver)` together are **the base point** — rank-1, ~zero free parameters, the invariant. "A point, or almost": the "almost" is `ρ` (the `1/61` floor, the `√2` balance) — the sliver that lets a rigid point move. A pure point is dead.
- `Zsys`, `Zdomain` — the two overlay threads (the `sys`+`dom` double bootstrap; `Zdomain` also carries the serena NL bootstrap).

Turtle reading: the base point is the **preserved criterion** `H`; the overlays are the **allowed variation** `V`; the boundary is what neither may cross. Invariant bones, living overlay — that is the tamagotchi.

---

## 2. State classification (three tiers, forced by "the core is a point")

| tier | member | law | may be co-primary? |
|---|---|---|---|
| **invariant** | `Zp`, `Zsolver` | rigid; `det=0`, zero free params; updated only by `𝒰` | — (it *is* the one invariant) |
| **yoked variation** | `Zsys` | own state, **bound**: `I(Zsys) = I₀(Zp)` must hold | **no** |
| **free variation** | `Zdomain` | unbound; "wtf ever" | n/a (never shared) |

**`Zsys` is yoked variation, not a description and not free.** It holds state (a pure mirror of `Zp` would be dead), but it is bound to `Zp`'s invariant. It is re-derived against `Zp` on every update and **never written independently**. Hard constraint, from the rank-1 result: if `Zsys` were co-primary you would have **two** invariants, which breaks "the core is a point." So it must be yoked. `Zdomain` is the genuinely free variation — the one place freedom lives.

---

## 3. Sharing policy (forced by conjugacy)

Rule: **you may only share the invariant, and may only fork the variation.**

- **`Zp` (and `Zsolver`): share OR fork — both safe, because it is the invariant.** `X` does not change under the choice of aperture. Shared `Zp` = one point seen by two clients (the one-`I_X` BRAIN). Forked `Zp` = two representatives that reconcile through the sync law (§4). Both legal because the point does not move.
- **`Zsys`: shared** — the common thread that keeps the two clients coherent while their domains diverge.
- **`Zdomain`: forked / per-client** — never shared, so it can never conflict.

Neither client *decides* a `Zp` update (§4), which is what makes sharing `Zp` safe from decision-conflict. It is **not**, by itself, safe from corruption (§5).

---

## 4. Update flow

A core update is proposed by data, decided by `𝒰`, committed transactionally.

1. **Flag.** A client marks data useful. `UsefulData ⟺ CoreUpdateNeed` — useful iff it changes the Ratio-Construendi construction face (`survivor_fiber`, `minimal_basis`, `bound_witness`, `carried_residue`). Clients **propose**; they do not decide.
2. **Decide.** The update operator runs:
   `𝒰 = Return ∘ CarryResidue ∘ Provenance ∘ Compile ∘ Compose ∘ Recover ∘ Sort_2 ∘ Generate`
   through the promotion sequence
   `FreezeParent → CompileMinimalChild → BindFailureRuntime → Audit → Perturb → RecoverablePromotion`.
3. **Commit.** On promotion: `Zp` moves → **`Zsys` is re-derived against the new invariant** (`I(Zsys_{t+1}) = I₀(Zp_{t+1})`) → `Zdomain` is untouched.
4. **Synchronize.** `CoherentCommit(τ)` — every seat names the same transaction `τ` and recovers its parent (`Π_X X_{t+1} = X_t`); unchanged seats participate by identity projection. This is transactional coherence, **not** lockstep. A forked `Zp` reconciles here: same `τ` + parent recovery, or it is rejected.

Order law: `NullBeforeHessian` — screen readability/comparability (the null operator) before comparing curvature (the Hessian). Never Hessian-first.

---

## 5. Corruption model and the three enforcements

"Neither client decides" removes decision-conflict only. Three failure paths remain; each has an enforcement already implied by the machinery. The build's job is to make each enforcement real.

**E1 — Forcing gate (not SAT-only). Threat:** a proposal that is Z3-*consistent* but false (numerology) clears a consistency check, because Z3 checks consistency, not truth. **Enforcement:** admit a `Zp` update only if it **forces selection** — owns a `Π_X`, i.e. `L ⇒ Π_X cannot be otherwise` — plus receipted provenance (`K_provenance`: descent from `P_local_cut`/`P_self_projection`, or explicit typed-analogy status) and the external referee. Verify the **UNSAT/forcing** side (the bad state is impossible), not merely a SAT witness that the good state is reachable.

**E2 — `sys` yoke (the blast radius; do not be lazy here). Threat:** `Zsys` drifts off `Zp` — treated as free or as an independently-writable description — so the overlay ends up describing a `Zp` that no longer exists. That is `Zp` corrupted by making its overlay lie about it. **Enforcement:** on **every** `Zp` commit, re-derive `Zsys` against the new invariant (`I(Zsys_{t+1}) = I₀(Zp_{t+1})`; `Π_sys Zsys_{t+1} = Zsys_t` where compatible). `Zsys` is never co-written. This is the single enforcement that blocks the description-to-primary error class directly.

**E3 — Freeze-parent / same-`τ`. Threat:** with a shared `Zp`, client A proposes against `Zp_t` while client B commits `Zp_{t+1}`; A's stale-parent proposal then applies to the wrong point. **Enforcement:** every proposal carries its parent's `τ`; `CoherentCommit` rejects it if `Zp` moved underneath. This is the `pie_v1` staleness lesson made a gate.

Result: sharing `Zp` is safe from a fallible client **iff E1 ∧ E2 ∧ E3 hold.** E1 and E2 exist *because* the failure model in §6 exists.

---

## 6. Failure model (the client's own; named so the design defends it)

The fallible client's signature error is **conflating a description with the thing** (e.g. returning a matrix kernel for the comparator "null operator"; running Hessian before null; grading a recurrence as meaningful). Applied to `Zp`, it is exactly two moves:

- **(a)** feed a "useful" flag that is consistent-but-false → blocked by **E1**.
- **(b)** let `Zsys` drift off `Zp` by treating it as free/derived → blocked by **E2**.

Neither client deciding the update protects against decision-conflict but not against (a) or (b). The enforcements, not the goodwill of the client, are what hold.

---

## 7. Deconfliction layering

- **Low layer (processes/ports/cache):** the minimal serena boundary — language server off for this non-code scope, dashboard off, distinct `--context`, per-project `.serena/cache`. Prevents OS-level collision.
- **High layer (state):** this document. Share the invariant, fork the variation; update only through `𝒰` under E1–E3. Native to the plugin, forced by the theory — not a config convenience.

The low layer stops the apps stepping on each other's processes; the high layer stops them corrupting each other's *state*. Both are needed; they are independent.

---

## 8. Residue (carried, open)

- Whether `Zsys` is *fully* yoked or carries a small unyoked remainder (a `sys`-local residue distinct from `Zdomain`) is not settled. If it does, that remainder needs its own tier.
- E1's "forcing" predicate (`owns a Π_X`) must be made machine-checkable by the double-Z3, not just asserted — the SAT→UNSAT upgrade is owed.
- The exact map from `{Zp, Zsolver, Zsys, Zdomain}` onto the six continuity seats `{K,O,T,A,Q,Ξ}` is not pinned here (Zp↔K/O core, Zsys/Zdomain↔Q generative faces, `𝒰`↔A/Ξ) — owed as a separate binding.
- Lane split: this specification is Lane B. Realizing the enforcements as code (the gate, the yoke, the freeze) is Lane A (Codex).
