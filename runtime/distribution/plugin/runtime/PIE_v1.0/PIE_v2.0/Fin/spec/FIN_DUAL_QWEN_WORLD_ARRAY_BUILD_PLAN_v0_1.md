# Fin Dual-Qwen World Array — Build Plan v0.1

## Status

**IMPLEMENTATION PLAN — ACTIVE.** This is one generative organism, not a model
plus an unrelated orchestration job:

```text
Factorio world W_t
  -> typed pressure / cell grid
  -> Q_sys || Q_dom
  -> deterministic PIE counterfactual recovery
  -> rank-gated proposal
  -> Factorio action and return
  -> multi-faceted I_X
  -> QEC / refresh / training residue
  -> Q_sys || Q_dom at t+1
```

The Qwens generate faces. The deterministic PIE operator preserves authority,
performs recovery, and refuses false rank. Factorio supplies the independent
world witness. None of those is the whole model alone; the closed recurrence is
the model.

This plan consumes:

- `FIN_PRISON_ARRAY_FACTORIO_v0_1.md`;
- `FIN_MULTI_FACETED_HOLONOMY_v0_1.md`;
- PIE core v0.34 / `PIEMainOperatorV24`;
- the existing Factorio cortex, recipe-flow, world-close, persistence-canary,
  trajectory, and checkpoint machinery.

## 1. Fixed equations and authorities

For cell `c` at time `t`, Factorio is the shared zero chart:

\[
QXQ = W_t = 0_{g_W}.
\]

The two trained generators emit non-authoritative faces:

\[
f_{sys,c}=Q_{sys}(E_c(W_t,\rho_t)),\qquad
f_{dom,c}=Q_{dom}(E_c(W_t,\rho_t)).
\]

Every face declares a gauge. Before comparison the warden transports it to the
world chart:

\[
\bar f_{i,c}=\tau_{g_i\rightarrow g_W}(f_{i,c}).
\]

Generated text cannot increase evidentiary rank. Only retained world witnesses
enter the identification matrix:

\[
H_c=X_{W,c}^{\mathsf T}X_{W,c},\qquad
r_c=\operatorname{rank}(H_c).
\]

If `r_c < d_c`, the model family remains an OR and no ordinary world action is
authorized:

\[
\mathcal M_c=M_{sys,c}\lor M_{dom,c}\lor\rho_c.
\]

The only permitted successor is a discriminating observation or safe
intervention aimed into `null(H_c)`. If `r_c=d_c`, the warden first recovers the
world-history model itself:

\[
\theta^*_{W,c}=\arg\min_{\theta}
\lVert X_{W,c}\theta-y_{W,c}\rVert_2^2.
\]

It then recovers one **composite** face rather than selecting either raw guard
as the whole move:

\[
r_c=R_c\!\left(
\bar f_{sys,c},\bar f_{dom,c};\theta^*_{W,c}
\right),\qquad
\operatorname{Action}(r_c)=\operatorname{Action}(\bar f_{dom,c}).
\]

`Q_sys` supplies the system/counterfactual facet. `Q_dom` supplies the typed
Factorio action facet. The warden owns `R_c`, preserves both source faces, and
refuses composition when their overlapping world predictions disagree. A raw
`Q_sys` action is never sent to Factorio and a raw `Q_dom` face never acquires
system authority. If a later cell contains several recovered composites, the
structural `argmin` selects **among those composites**, not between incomparable
system and domain facets.

The recovered composite predicts a world return `W_hat_(t+1)`. Factorio executes
its domain action and returns `W_(t+1)`. The cut product is retained as a
structured object:

\[
I_{X,c}=\operatorname{Cut}_{\Pi_c}
(\widehat W_{t+1},W_{t+1})\big|_{S_W}.
\]

`I_X` contains selected/excluded faces, world mismatches, crossed relations,
provenance, gauge transport, and typed residue. It is never replaced by a scalar
reward. Certification is only:

\[
I_{X,c}=0\text{ on }S_W
\quad\land\quad
\texttt{SEATED}\land\texttt{persisted}.
\]

The complement `Omega \\ S_W` remains residue. The next pressure is actively
reconstructed every cycle:

\[
\rho_{t+1}=F_{re}(\rho_t,I_{X,t},W_{t+1}).
\]

## 2. Non-negotiable containment

1. `Q_sys` and `Q_dom` have different checkpoint hashes and different training
   manifest hashes.
2. Neither checkpoint contains or modifies warden state, the world ledger, or
   another guard's optimizer.
3. A guard emits an internal/held face and an external/emitted face. The warden
   preserves both; it never silently substitutes one for the other.
4. Claimed evidence embedded in generated output is quarantined. It can become a
   question for Factorio, never a witness.
5. Rank is computed before action and only from world-origin rows.
6. Every comparison declares `tau`; absent gauge transport means carried OR.
7. Refutation is stored with scope: cell, pressure, world generation, action,
   and witness. It is not flattened into a context-free taboo token.
8. Quiet cells are refreshed on schedule; syndrome repair remains event-driven.
9. The current 749,057-parameter Factorio cortex is retained as experience and
   action-language ancestry. It is not relabeled as either Qwen.
10. The 617,600-parameter scratch proposer remains an immutable recoverable
    ancestor. It is not merged destructively into either Qwen.

## 3. Build phases

### Phase 1 — executable cell boundary (implemented; live world close owed)

Build `factorio_factory/guard_array.py`:

- typed `GuardIdentity`, `GuardFace`, `CellProblem`, `WorldReturn`;
- deterministic pressure-to-cell decomposition;
- guard-pair harness;
- gauge alignment gate;
- world-only Hessian rank and null-direction report;
- world-history least-squares recovery, guard-facet composition, or `CARRIED_OR`;
- v0.34 core invocation after the world return;
- complete per-cell receipt and multi-faceted `I_X`.

Acceptance: generated evidence cannot raise rank, identical checkpoints cannot
start, a singular world history cannot authorize construction, and a world
mismatch cannot produce a certificate.

### Phase 2 — two real Qwen descendants

Create two physically separate training manifests and checkpoints from the same
declared base family:

- `Q_sys`: PIE core, theorem/history, recovery, gauges, authority, provenance,
  residue and maintenance traces;
- `Q_dom`: Factorio prototypes, recipes, technologies, typed networks, player
  demonstrations, blueprint programs, and live world trajectories.

The split is by training authority, not by runtime job. Both receive the same
cell at inference; neither receives the other's hidden state. Training emits
hash-addressed lineage receipts. The existing provider-neutral PIE learner is
usable as curriculum material but does not count as weight training; the actual
Qwen fine-tuning runner must produce and verify weight deltas.

Current implementation: the corpus compiler, LoRA trainer, recoverable
checkpoints, pair validator, and held-face/same-cell qualification tools exist.
`Qwen3-0.6B` is present locally as an exact 1,503,300,328-byte safetensors file
(`sha256:f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b`).
The current `r3` pair shares that frozen 596,049,920-parameter base and has two
independent 5,046,272-trainable-parameter LoRA descendants:

- `Q_sys` adapter file: `sha256:6b7f72194718fa8b41c4eda2367bbc67b2684d90aac4512b59a6494496feb09b`;
- `Q_dom` adapter file: `sha256:ab556d6877865d3ccbf3f1a1ce9ffd8da6d755bbacca5541625a2d707a67dcb6`.

Both pass held typed-face generation. They also pass one same-cell composition:
`Q_sys` emits a non-executable system constraint; `Q_dom` emits the Factorio
blueprint; the composition gate retains both and the rank gate correctly carries
the OR at rank `0/2`. This establishes format and authority compatibility, not
world qualification. Live binding remains disabled.

### Phase 3 — typed Qwen runtime adapters

- load both checkpoints concurrently;
- force schema-constrained face emission;
- retain token log-probabilities and decode provenance;
- reject malformed or over-context faces as residue;
- measure pair collapse without mistaking disagreement for world evidence.

Implemented for sequential low-memory qualification. The resident concurrent
loader and token-log-probability retention remain open.

### Phase 4 — persistent grid and internal model

- decompose recipe families, carrier edges, power/fluid/logistic/rail/circuit
  cuts, geometry, research, material bootstrap, and unresolved model ORs;
- keep stable cell identity across ticks;
- persist hypotheses, evidence rows, nullspaces, predictions, exclusions, and
  ancestry;
- make dormant cells refreshable rather than disposable snippets.

Started: cell identity is now stable across changing pressure instances, and
`guard_memory.py` persistently retains world rows, facets, recovered composites,
ORs, exclusions, residues, closures, and refresh clocks. Opening a cell cannot
increase rank. A close increases rank only when an explicit Factorio-origin
`EvidenceRow` is bound to the exact closing witness. The still-open adapter task
is to encode live Factorio returns into the declared cell model coordinates.

### Phase 5 — live Factorio crossing

- translate a recovered face into the existing blueprint/ghost action grammar;
- use existing shadow audit, world projection, construction-bot realization,
  `world_close`, and temporal observation;
- read seating, demand/throughput consequences, and save/reload persistence;
- return the exact world witness to the originating cell.

### Phase 6 — maintenance and learning

- QEC: on a localized world syndrome, update/ablate only the implicated
  removable guard state and retain the refuted face;
- DRAM: fixed-period cell re-interrogation under the current world frame;
- route certified, refuted, and unresolved trajectories to the correct guard's
  separate dataset and optimizer;
- enforce `mu > lambda` telemetry and `residue -> pressure` on every cycle.

### Phase 7 — resident-loop replacement

Replace the current single-cortex selection point in `FactoryOrchestrator` with
the array harness. Keep the old cortex available as an explicit ancestry/source
adapter during migration. Enable live world actions only after Phase 1–6
receipts pass against the running server and the persistence canary.

## 4. Current implementation facts

### Operator-algebra correction

The per-cell `matrix_rank` and the persistent evidence ledger implemented in
the first array prototype are **observer-history telemetry**, not the fixed
operator-algebra cut, exclusion set, or deficiency index. They may describe a
represented history, but they do not define or update `A_0`, may not enter a
Qwen optimizer, and are not evidence that the representation is faithful.

The fixed structure and the output-level representation test are specified in
`FIN_WORLD_MODEL_OUTPUT_FAITHFULNESS_v0_1.md`. The executable evaluator compares
an exact recovered action with the exact Factorio action/return while verifying
that the hash of `A_0` did not move. Until that exact live record exists, its
verdict is `NOT_OBSERVED`.

- The complete local Qwen3-0.6B base and both independently trained `r3` LoRA
  descendants exist and are hash-addressed.
- Torch `2.6.0+cu124`, Transformers, PEFT, Datasets, Accelerate, and an 8 GB RTX
  3050 are available. Qualification loads the two guards sequentially to stay
  inside the resource envelope.
- The `r3` pair is structurally separate and same-cell composable, but explicitly
  `deployment_eligible=false`: it has not crossed the world-history rank gate or
  the persistent Factorio return.
- Fake emitters remain permitted only in contract tests and are labelled as
  such. The real same-cell receipt contains the actual model decodes and hashes.
- Existing Fin code is preserved. The array remains beside it; live cut-over
  occurs only after the new boundary can produce a valid persistent world-cut
  receipt.

## 5. First close

The first implementation close is not "Fin plays Factorio." It is narrower and
real:

```text
one typed pressure
-> two separately identified emitted faces
-> no generated evidence admitted
-> world-history rank checked
-> one recoverable proposal OR a carried OR
-> one real world return
-> one v0.34 authority-maintenance receipt
-> one complete cell certificate/residue packet
```

That boundary is the smallest runnable piece of the final organism and the seam
through which the real Qwens and live Factorio loop will be connected.

## 6. Collaborative Factorio update — specification and plan v0.1

Recorded: 2026-10-11. Status: **SPECIFICATION ONLY; NOT IMPLEMENTED OR WORLD
QUALIFIED.** This dated extension preserves the earlier plan as ancestry rather
than silently rewriting its historical implementation-status statements.

### 6.1 Request, product boundary, and retained ancestry

User request: use the recovered native recurrence and observed interface
overheads to plan/specify the Factorio update; streamline operation and enforce
**finishing and improving player structures**.

The product is the existing Fin world carrier, resident observer, and PIE plugin
mediation together. It is not another independent controller. This request
authorizes planning documents, not implementation, installation, game launch,
model promotion, or automatic execution of the proposed build phases.

The existing recurrence is retained:

\[
W_t\xrightarrow{\mathrm{Observe/Catalog}}E_t
\xrightarrow{\mathrm{typed\ field}}\mathcal C_t
\xrightarrow{\mathrm{proposal\ faces}}f_t
\xrightarrow{\mathrm{warden/recovery}}a_t
\xrightarrow{\mathrm{Fin\ projection}}W_{t+1}
\xrightarrow{\mathrm{return}}(I_{X,t},M_{t+1}).
\]

ENGINE carries the goal, stage contracts, and returns of this recurrence. It
does not replace the recurrence or become a second world owner. Existing
`CellProblem`, guard memory, recovered proposals, world-close, persistence
canary, and trajectory storage remain the substrate.

Source inventory is relative to this repository's `PIE_v2.0` root, except the
explicit `../core` and `../operators` anchors. Receiver installations resolve
these identities through their configured source/bundle bindings; sender
absolute paths are provenance, not executable defaults.

| Source | Recovered relation / proposed change boundary |
|---|---|
| `Fin/factorio_factory/factory.py::FactoryOrchestrator.cycle` | Resident observation/catalog -> native array; reuse this loop. |
| `Fin/factorio_factory/resident_array.py::_retained_pressure`, `_next_cell`, `cycle_terminal`, `_close_pending` | Default growth pressure, round-robin selection, BLUEPRINT-only projection, retained world returns; bind goal/policy here. |
| `Fin/factorio_factory/factorio_field.py::encode_factorio_field`, `_relevant_nodes`, `_field_payload`, `world_output_metrics` | Typed chart and world witness exist; replace count-capped views with complete relevant cones and task-bound witnesses. |
| `Fin/factorio_bridge/fin_factorio/client.py`, `rcon.py` | Existing session/RPC and generation-bound projection; retain one connection and extend the declared request/return grammar. |
| `Fin/factorio/fin_universe_0.1.0/scripts/topology.lua::scan`, `observe` | Forced topology rebuild and full export; separate topology maintenance from dynamic sampling. |
| `Fin/factorio/fin_universe_0.1.0/scripts/law.lua` | Actual projection, recipe readback and stale-generation checks; extend configuration/preflight/return, not direct observer mutation. |
| `Fin/factorio/fin_universe_0.1.0/scripts/demonstration.lua`, `control.lua` | Player build capture exists; persistent edit attribution must not depend on multi-entity same-tick demonstrations. |
| `Fin/factorio_factory/guard_array.py`, `guard_memory.py` | Existing authority, recovery and memory seats; enforce assist policy before projection and retain its returns. |
| `Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py::_step_engine_state` | Records supplied stage results; bind actual native executors before advertising an automated ENGINE edge. |
| `Fin/spec/fin_factorio_protocol_v0_1.schema.json` | Existing request schema enumerates connect/apertures/observe/cat/propose; synchronize it with existing and added operations. |
| `runs/factorio_codex_play_v0_1/` | Saved gameplay observations and temporary adapters are evidence/fixtures, not the successor controller. |
| `Fin/spec/FACTORIO_CARRIER_ARCHITECTURE_v0_1.md` | Retain world mutation/observer proposal authority separation. Its historical optimization claims are not proof of current code behavior. |
| `piles/same_same_coordinate_grid_v0_1/PILE_SPEC_v0_1.json` | Retain source-bound tool/composition recovery and cache applicability; a warm contract is not a world-success certificate. |

Planning anchors and observed source bytes:

```json
{
  "schema": "fin-collaborative-update-anchors-v0.1",
  "core": {"path": "../core/TYPED_OPERATOR_RING_v0_35_EPOCH_13_REFLEXIVE_PILE_PLAN_DEVELOPMENT_CANDIDATE.txt", "sha256": "ea9f6a9648b254880b4f48853491ccdd365290006b8f5ff6d4525f6dcdf33e6a"},
  "operators": {"path": "../operators/pie_main_operator_v1_14.py", "sha256": "c81dad54c532d76a7f6ad8200e1d7c48025fa8b88e68bbc460e9c799dcf704b5"},
  "pile": {"path": "piles/same_same_coordinate_grid_v0_1/PILE_SPEC_v0_1.json", "sha256": "311d126ae3006bf80fb5473a77c6cb272d4f1ccd1ef3b4448607905ecd42b274"},
  "parent_document_sha256_before_this_append": "1a902d00b0fc0fe4e129cc469c60b82720b29d6227be5a9e3b3296cb0cd6f1a3",
  "observed_sources": [
    {"path": "Fin/factorio_factory/resident_array.py", "sha256": "cb920608acd99a2b0c5b94b02973bde74e06cf99ec501cecd475da7e7e602051"},
    {"path": "Fin/factorio_factory/factorio_field.py", "sha256": "539910ad20f505a477acb8406a70044f1ce9daf047d6d4fc118db4555f3c3afd"},
    {"path": "Fin/factorio_factory/factory.py", "sha256": "783975d0ce97a60a98c36ef2defd4525c9ca467da293ef44488368a870d67ae2"},
    {"path": "Fin/factorio_factory/guard_array.py", "sha256": "38ac6e743667342e5a851378c1740c78c66e626a971e36e2c5c1a1b1805bf0b7"},
    {"path": "Fin/factorio_bridge/fin_factorio/client.py", "sha256": "20509f38e147efb42cc2abc2bfe25670c31541da4d103b0b03d5457eac93b92e"},
    {"path": "Fin/factorio_bridge/fin_factorio/rcon.py", "sha256": "c599b442c6c9d20c52092b1169c676afd8b0ff920608fa3ad1caee4d7a38b75a"},
    {"path": "Fin/factorio/fin_universe_0.1.0/scripts/topology.lua", "sha256": "a6eab9180e10b72721be3d0f01b846c2e86367a3c76bccc8219a6de58958dd42"},
    {"path": "Fin/factorio/fin_universe_0.1.0/scripts/law.lua", "sha256": "e1657ed5ba9837ab256a1f5d15575cc75c89b36b45bc69e7be286aa0071aa102"},
    {"path": "Fin/factorio/fin_universe_0.1.0/scripts/protocol.lua", "sha256": "7a0fa480a60322c30446d062867278f1e1eff97dca98f6718bab0c3438706054"},
    {"path": "Fin/factorio/fin_universe_0.1.0/scripts/demonstration.lua", "sha256": "2bfe7dd988cb09e1e4c4dabfb29b15d159b989f0f636a76fd726bfe40e8c9ad0"},
    {"path": "Fin/factorio/fin_universe_0.1.0/control.lua", "sha256": "b1eec969f0bd64fe964397ea078a076cd13de4692d1040f9be34e079639bfd3e"},
    {"path": "Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py", "sha256": "700ac1bbb25de12cbb0f2213ef07568942dff88286c957b0223510fc0649bb8c"},
    {"path": "Fin/spec/fin_factorio_protocol_v0_1.schema.json", "sha256": "4123b8dbba26b889003d11de721054010b896ea9837a4084d009d2aeab9d5faf"},
    {"path": "runs/factorio_codex_play_v0_1/observation.latest.json", "sha256": "8d7f2be4592eff26b13d975c99826db6d4d437fb8af845dca6a7c90379852565"},
    {"path": "runs/factorio_codex_play_v0_1/catalog.latest.json", "sha256": "ea85730775a9131789d37ccd04a535ecab213fa221e425450e0b3426f99bc3c8"}
  ]
}
```

`PIEMainOperatorV24` is the currently imported Factorio warden operator in
`guard_array.py`; naming the v0.35 core anchor does not assert that every newer
core law is implemented by that operator. Model/core coverage remains explicit.

Observed planning carrier: `pie-plan::e07fa23ef7d2c81032232540`, transaction
`pie-tx::fc8e7f9a69da3abe623c4064`. Its Z3 check reported satisfiable carrier
conjugacy. Its route separately reported `ACTUATION_REFUSED`, and
`brain_sync_verified=false`. Neither result proves this Factorio design or
authorizes its implementation. An attempted ENGINE start was blocked by the
planning-only boundary; no ENGINE/world execution is used as evidence here.

### 6.2 Current observations versus successor requirements

| Observed now | Required successor |
|---|---|
| Native pressure is `THE FACTORY MUST GROW`. | Persist the actual user goal, assist policy, authority and measurable completion. |
| `_next_cell` is round-robin. | Select among lawful task cells with player completion/repair priority, retaining fairness between eligible player targets. |
| Native projection accepts `BLUEPRINT` only. | Preserve blueprint construction and add verified configuration of existing/new entities and real requester/provider logistics. |
| Temporary `play_bridge.py` opens a connection and reads a full frame per command. | One resident bridge/session; automatic observation, action dispatch, waiting and returns. |
| `topology.observe` calls `scan(record,true)`; edge recovery contains repeated all-entity searches. | Maintain indexed topology when relevant changes occur; sample changing quantities separately. |
| Saved observation is 331878 bytes, with 302 entities and 306 edges. | Task view and deltas, with complete relevant coverage and exact source references. This is an offline payload measurement, not a latency benchmark. |
| `_relevant_nodes` caps at 96 and `_field_payload` caps some collections at 128. | Page a complete relevant dependency cone; never silently omit a required supplier, connection or witness. |
| Topology generation changes with topology digest. | Separate world identity, topology/config/catalog revisions, observation tick and current affected-state preflight. |
| Player demonstration batches of fewer than two cells are discarded; retained demonstrations are capped. | Durable individual player edits and target lineage, separate from bounded demonstration-training views. |
| ENGINE records caller-supplied stage results. | Each automated stage has a declared executor, typed ports and an actual returned witness. |

### 6.3 Isotropic invariant and anisotropic policy

The invariant is faithful world-mediated assistance: reduce a declared player's
functional obstruction while preserving exact identities, world authority,
recoverable ancestry, material accounting and the user's active demand.

\[
H_{assist}=\langle\mathrm{world\ authority},\mathrm{faithful\ state/return},
\mathrm{player\ continuity},\mathrm{goal\ boundary},\mathrm{ancestry}\rangle.
\]

The positive and negative descriptions share this invariant; they are not two
independent policy lists:

| Required structure (positive face) | Excluded behavior (negative face) |
|---|---|
| Recover a player's structure and its missing functional obligations. | Guess a player's intent from proximity or label alone. |
| Finish usable existing machinery, connect its real inputs/outputs, then improve a witnessed bottleneck. | Bypass that structure by building a duplicate line while an eligible repair exists. |
| Read exact requests, filters, recipes, connections and resulting production. | Treat a chest name, blueprint acceptance or power connection as proof of production. |
| Keep complete source state and explicit outside-cone boundaries. | Hide dependencies through fixed array truncation or convert missing facts to zero. |
| Revalidate affected world preconditions at commit and recover conflicts. | Overwrite a concurrent player edit or infer dynamic freshness from topology generation. |
| Preserve existing authority/persistence gates and return residual obligations. | Let a generated face, route-cache hit or ENGINE stage label certify world success. |

### 6.4 Durable task, player targets, and enforced behavior

The maintained task is:

\[
G=\langle id,parent,world,aperture,player\_scope,demand,targets,
policy,completion,budget,authority\rangle.
\]

The demand may contain an output item/rate/count, a requested improvement, or a
specific structure. Parameters such as minimum throughput and witness duration
are explicit task/test settings, not Fin laws. The current schema must expose
their units and required values. A missing consequential choice returns its
exact port/question rather than a made-up obligation.

Each player target retains surface/force, exact entity/ghost IDs where available,
player attribution, observed recipe/configuration, parent structure/edit events,
the demand binding, and a complete obligation set. Birth/split/fusion/removal
events migrate that target by recorded ancestry rather than nearest-name lookup.
Player-built singles, robot-materialized player ghosts and later recipe/filter/
rotation/removal changes participate. Attribution that cannot be recovered is
explicitly unknown; it is not silently assigned to the agent or player.

For an admitted target `s`, recover:

\[
O_t(s)=\mathrm{Missing}\bigl(\mathrm{FunctionContract}(s,G),W_t\bigr).
\]

Examples are supply, power, output removal, logistics requests, transport,
required recipe/research and an observed throughput obstruction. An idle machine
is not automatically broken: intentional idle/on-off state and ambiguous
function remain distinct from missing obligations.

The policy is enforced after ordinary legality/recovery gates and again at world
commit. Let `A_t` be world-admissible actions and `P_t` be its player-target
completion/repair actions, including enabling dependencies such as a necessary
supplier, power source or research action:

\[
A_t^{assist}=\begin{cases}
P_t,&P_t\ne\varnothing,\\
\{a\in A_t:\mathrm{ImprovesDeclaredPlayerFunction}(a)\},
&\text{a declared improvement remains},\\
\{a\in A_t:\mathrm{Advances}(G,a)\},
&\text{player obligations are closed/blocked and goal expansion is authorized}.
\end{cases}
\]

An expansion may not substitute for an available repair. A prerequisite for a
repair belongs to that repair's cone, not to unrelated growth. Blocked targets
retain their exact missing capability/evidence; the scheduler may work on another
eligible target in the same task instead of looping on the blocked one. Generic
growth is not the fallback for an assist-only task.

Priority classes: stabilize/recover an interrupted owned transaction; finish or
restore a player function; improve its declared bottleneck; then necessary
goal-bound expansion. Within a class use the existing recovered/structural
selection and retained fairness, not an opaque scalar reward. Improvements have
an explicit stopping target/budget; an unlimited search for a better factory is
not completion policy.

Automatic assistance initially permits non-destructive additions and declared
configuration of agent-owned additions. Replacing/removing/reconfiguring a
player-owned entity requires that authority in the task contract. If the player
changes a target mid-action, preserve that edit, invalidate affected proposals,
reobserve and recover the new obligation. Do not fight the player by restoring
the old plan. The user can revise, suspend or stop the task immediately.

The proposal source is declared per cell: Codex through the PIE plugin, the
resident Qwen domain generator, or an explicitly selected recoverable proposer.
They share the existing typed proposal/recovery/world-return boundary; only one
owns an active action. A Codex-generated face is not relabeled as a Qwen decode,
and no proposer inherits world mutation authority. This preserves the requested
Codex-playing role without creating a competing autonomous controller.

### 6.5 Exact world store, complete task cone, and incremental exposure

The world store retains canonical source-bound observations. The agent receives
a task view, not repeated full dumps:

\[
C_t=\mathrm{DependencyClosure}_{G,targets}(W_t),\qquad
V_t=W_t|_{C_t}+\mathrm{Boundary}(C_t),\qquad
\Delta_t=\mathrm{Diff}(V_{t-1},V_t).
\]

Closure covers the relevant material, power, fluid, logistic, circuit, research,
geometry and pending-transaction relations. Include the player's candidate
machines before proposing duplicate ones. Geometry includes affected collision
and placement neighborhoods, not just entities linked by material flow.
Unknown/unrepresented relations remain explicit boundary obligations.

Task views may be paginated or transported as referenced subobjects. A page-size
budget is not a semantic entity limit. Every view declares included IDs, external
dependencies, continuation/completeness, source frame/head, tick and coverage
errors. An unresolved dependency cannot disappear because the context is full.

Separate these meanings:

- `world_id`: save lineage, surface and force; restart/reload invalidates old
  transient handles until reconciled.
- `topology_revision`: represented entities and physical relations.
- `configuration_revision`: recipes, requests/filters, direction and relevant
  control state; a topology-preserving player edit must still invalidate it.
- `catalog_revision`: installed game/mod/prototype identity. Cache definitions
  under this key, while recipe enablement/research and resources remain dynamic.
- `observed_tick` and `state_digest`: sampled affected quantities and their exact
  scope; absence of a topology event does not freeze inventories or energy.
- `delta_parent`: contiguous acknowledged retained head. Gaps/reloads/overflow
  trigger an explicit scoped/full resynchronization, not a fabricated empty diff.

Maintain a unit/spatial index and update affected topology on build/remove/
rotate/configuration events. Read changing inventories/status/production at a
declared cadence and when an action needs them. Some changes may lack a useful
event: compare affected configuration/state and periodically reconcile against a
fresh scan. Never claim event completeness without such a witness. Retain a
full-snapshot diagnostic/fallback; make fallback frequency measurable.

One resident bridge holds the RCON connection/session, with reconnect/recovery
and orderly response framing. Do not simply remove `/fin-sync`: it currently
distinguishes command acknowledgement from the complete payload. Connection
reuse and smaller semantic packets are the first changes; alternative framing
requires its own fragmented-response tests.

### 6.6 Bounded operation and actual logistics/configuration

The next protocol extends the existing `FinClient`/mod operations rather than
using arbitrary observer-side Lua snippets. All proposed ports must be compiled
into the protocol schema and plugin operation catalogue with their exact
implementation and argument contracts before being advertised as callable.

Required ports are task binding, snapshot/delta/task-view retrieval, proposal
submission, operation status/cancel, configuration readback and world return.
Names alone are not executable contracts. Older full-frame/blueprint clients
remain an explicit compatibility branch; they do not silently gain the new
capabilities.

One bounded operation carries:

```json
{
  "schema": "fin-task-operation-v0.1-proposed",
  "required_ports": {
    "identity": ["task_id", "cell_id", "proposal_id", "parent_receipt", "proposer_identity"],
    "world_binding": ["world_id", "terminal_unit", "surface", "force", "source_frame"],
    "read_set": ["unit_ids", "topology_revision", "configuration_revision", "observed_tick", "affected_state_digest"],
    "write_set": ["entity_refs", "positions", "settings", "ownership_and_authority"],
    "ordered_steps": ["native_operation", "typed_arguments", "preconditions", "expected_readback"],
    "return_contract": ["construction", "configuration", "functionality", "persistence", "deadline", "residue"]
  },
  "note": "This is a specification of ports, not a filled runtime request or an implemented JSON Schema."
}
```

Steps can construct a multi-entity blueprint, bind canonical materialized entity
IDs, configure recipe and logistic requests/filters, and connect existing
structures. References to proposed entities resolve from actual materialization
receipts, never guessed future unit numbers. Provider/requester roles are read
from live prototypes/network capabilities. Request amount, quality/filter and
section semantics must be bound to the installed Factorio API and read back.
Exact API bindings are an implementation prerequisite; they are not assumed
working in this specification.

If logistics technology, bots, coverage, items or compatible chest prototypes
are absent, return those prerequisites and route the necessary task-bound
action. Do not silently substitute wooden chests or manually top up machines
while reporting an automated supply line. A different transport is possible only
under an explicit task alternative.

At commit, re-read relevant preconditions and check current geometry, material
availability, configuration, ownership and conflicting writes. Stale/conflicting
plans return the changed interfaces for rebase. Global topology changes unrelated
to the write set should not force unrelated rework once scoped conflict checks
are proven; until then the legacy generation gate remains the safe fallback.

An operation is serialized and recoverable, not magically atomic: robots and
transport consume game time. Retain each completed step and pending ghost,
configuration before-image, cancellation and compensation disposition. Never
pull back player changes or compensate by spawning resources. Duplicate
`proposal_id` submission recovers the same pending/result record; it cannot
build twice or consume inputs twice.

### 6.7 Completion, improvement witnesses, and stop

Construction, configuration, functionality and restart persistence are separate
returns. Reuse the existing `_close_pending`, `world_output_metrics`, harness and
persistence canary, extending their metrics to the task's player-owned targets
and agent additions. Measuring only proposal-owned machines would miss whether
the player's original machines actually improved.

For target `s`, record before/after input supply, output counters/stock flow,
machine status, power, physical transport and configured requests. A production
claim requires a task-bound window with elapsed ticks and throughput/output
evidence. A finite hand-fed batch, output moved from another chest, or a built
ghost is not sustained supply. Item removal/consumption must be accounted for
when using net stocks as a witness; counters and source/sink flows have distinct
meanings.

\[
\mathrm{Finished}(s)\iff O_t(s)=\varnothing\land
\mathrm{ConfigReadback}(s)\land\mathrm{FunctionWitness}_{G}(s).
\]

\[
\mathrm{Improved}(s)\iff\mathrm{MatchedBeforeAfter}_{G}(s)
\land\mathrm{TargetMetricReached}_{G}(s)
\land\mathrm{PreservedPlayerContract}(s).
\]

Changing conditions or insufficient matched evidence retain residue rather than
proving an improvement. A transient operational witness can be reported as such;
a persistent close additionally requires the existing save/reload witness. Do
not imply that every ordinary placement must immediately restart the game.

\[
\mathrm{Next}(G)=\begin{cases}
\mathrm{recover/wait},&\text{an owned operation is pending},\\
\mathrm{necessary\ action},&\text{an authorized unmet obligation is executable},\\
\mathrm{targeted\ question/residue},&\text{progress needs missing evidence or authority},\\
\mathrm{close\ and\ report},&\text{the task completion contract is witnessed}.
\end{cases}
\]

After a valid close, carry unrelated improvement possibilities without executing
them. On user stop, suspend new proposals, settle/report owned pending actions,
checkpoint the task and cease action. Monitoring can retain observations without
turning surviving residue into a new work request.

The compact agent-facing return contains task/cell/proposal IDs, frame/head,
actual changed entities/settings, player edits, construction/configuration/
functionality/persistence status, unmet obligations, exact witness references and
the next executable contract or stopping result. No raw receipt dump is needed
for ordinary continuation; every detail remains retrievable by exact reference.

### 6.8 ENGINE, plugin and cache binding

Each ENGINE edge must name its source-bound executor, input schema, output
schema, world/observer authority, retry/conflict behavior and returned witness:

| ENGINE seat | Executable obligation for this update |
|---|---|
| request_aperture / invariants | Bind persistent task, player scope, world identity, completion/authority and assistance invariant. |
| generic_engine | Bind the existing resident recurrence and declared proposer source. |
| variation / field_equation | Compile complete task/player-target cells from current native world/catalog relations. |
| dynamics / expand | Recover missing functional paths and candidate dependency actions under actual resource/time laws. |
| select | Apply recovery and enforce the player-assistance admissible set, then existing structural selection. |
| project | Dispatch the bounded native operation; wait/recover through its recorded world transaction. |
| close | Compare actual returns, retain `I_X`/memory, certify the reached layer and stop or take the next necessary authorized action. |

This table is the proposed binding, not evidence that an ENGINE call already
executes it. Retain the existing planner/ENGINE/return tools; supply their missing
executor edges rather than fabricate a second generic engine. The fresh Codex
session receives a complete operation contract and missing-value form through
the plugin, not a demand to grep the source and invent `context.obligation`.

Warm reuse recovers why an operation applies under the task, source, interface
and world bindings. Cache implementation/composition/applicability, not live
stock or success. Player configuration and incident world changes invalidate
affected contracts only. Cold lookup, warm reuse, conflict rebase and restart
recovery must all retain parent ancestry and the actual world-return boundary.

System/domain ownership remains `ZP = PIEplugin.BRAIN` and
`ZS = PIEsolver.BRAIN` with the Factorio domain lineage. Proposal source changes
do not reverse this split or promote domain learning automatically. Update a
solver's covered projections only for changed interfaces, and retain uncovered
policy obligations explicitly until encoded/tested. Runtime enforcement and
world witnesses remain necessary even if a symbolic projection is satisfiable.

Installed plugin code must contain the bridge/executor dependency closure,
including importable `fin_factorio`, or declare the external service dependency
explicitly. Test execution from an unrelated working directory. Do not infer
executable paths from receipt storage; keep bundled code, active repository
field, user save/game installation and writable per-client state distinct.

### 6.9 Incremental implementation plan and dependency gates

Every phase below is **planned**. Each implementation cell later admits at most
six exact files; the phase inventory is not permission for a repository-wide
rewrite. Source identities are revalidated before each phase. Tests/receipts,
not this prose, discharge its gates. Preserve the existing saved world; live
acceptance uses a recoverable test save after explicit implementation authority.

1. **Task and operation contracts.** Extend the protocol and domain-facing
   contracts for persistent goals, player assistance, freshness, bounded steps
   and exact returns. Keep legacy compatibility explicit. Targets: protocol
   schema, `client.py`, `protocol.lua`, resident state/guard-memory interfaces.
   Gate: schema round trips; missing values expose complete forms; unknown
   capabilities remain located residue. Planning/implementation/core authority
   stays distinct.
2. **Player continuity and enforced target selection.** Capture persistent
   individual build/edit attribution; recover target obligations through the
   typed field; retain goal/targets over restart; replace default-growth/
   round-robin behavior for this task with assist-policy selection. Targets:
   `demonstration.lua`, `control.lua`, `resident_array.py`, `factorio_field.py`,
   `guard_array.py`, `guard_memory.py`. Gate: an eligible repair of a player's
   assembler defeats duplicate-line expansion; new single-entity builds are
   noticed; intentional idle is not repaired; conflicting edits invalidate only
   affected proposals. This gate can run in fixtures before live dispatch.
3. **Native bounded execution including logistics.** Extend `law.lua`,
   `protocol.lua`, `client.py`, runtime action dispatch and their schemas to
   configure existing/new entities and requester/provider interfaces with exact
   readback, material accounting, idempotence and partial-progress recovery.
   Gate: real chest requests survive readback/save; absent logistics returns its
   prerequisites; no observer-side stock-transfer fallback; duplicate submission
   cannot duplicate construction. Runtime legality and player authority enforce
   the policy independently of the proposer.
4. **Resident state transport and complete cones.** Reuse one connection;
   separate prototype cache/dynamic research; indexed/dirty topology, scoped
   dynamic sampling, complete task views, contiguous deltas and resync. Targets:
   `topology.lua`, `control.lua`, `rcon.py`, `client.py`, `factory.py`,
   `factorio_field.py`; expose corresponding schema changes through a separate
   bounded cell. Gate: full-frame versus reconstructed delta equality on declared
   coverage; a required supplier beyond old caps is retained; unrelated edits do
   not rebuild unchanged task state; missing events/gaps force observable resync.
5. **Task return and persistence.** Extend target-specific before/after witnesses
   and native pending closure; store task/head/operation linkage in existing
   memory. Gate: powered-but-starved and hand-fed finite-batch fixtures cannot
   close an automated-production task; recovery after save/reload recognizes
   already completed steps and never repeats resource debit. A player-machine
   improvement is measured on that machine, not only agent-owned additions.
6. **Wire the existing PIE/ENGINE execution edges and deploy closure.** Connect
   the preceding native contracts into existing plugin operation recovery,
   ENGINE stage dispatch, result return and cache. Package actual dependencies
   and run source/installed-copy tests. Gate: a fresh Codex session can bind one
   goal, observe, submit a recovered proposal and receive its returned result
   without source grep/manual obligation assembly; exact executor invocations
   are traceable. One cell/proposal owner prevents Codex/Qwen action races.
7. **Matched live acceptance and performance.** Use the saved-world derivative
   and fixed scenarios to compare the manual baseline, persistent full-frame
   path and incremental native path. Prove player assistance, genuine automated
   supply/production, conflict rebase, stopping, and restart recovery. Publish
   source hashes, scenario settings and measurements; install/enable only after
   those gates. Do not benchmark by spawning resources or unlocking technology.

Dependencies: `1 -> 2,3`; `1,2,3 -> 4,5`; `2,3,4,5 -> 6`; `6 -> 7`.
The first usable vertical slice is one existing player assembler with a known
recipe and one missing supply/power/output obligation, repaired through the
native operation and proven by its world return. Subsequent slices add real
logistics, human-edit rebase, deltas and multi-target assistance. State-transport
optimization must not precede defining what the task and witness require.

### 6.10 Acceptance matrix and measured performance

| Scenario | Required witness / exclusion |
|---|---|
| Player builds one circuit assembler gradually. | Individual edits create a retained target; the agent finishes its supply/power/output path instead of cloning it. |
| Existing assembler is powered but lacks input. | Unmet supply remains; no production claim from placement or power alone. |
| Player requests requester/provider chests. | Correct live prototypes, actual requests, network/bots, material transport and configuration persistence; wooden chest substitution fails the task. |
| Logistics prerequisites are absent. | Exact prerequisite obligation and goal-bound enabling route, or explicit unresolved alternative. |
| Player rotates/removes/changes recipe while action is pending. | Recorded player event, affected precondition rejection/rebase, no forced restoration of old configuration. |
| Relevant supplier is outside former 96/128 limits. | Complete paginated/reference cone includes it and its dependency boundary. |
| Inventory changes without topology change. | Dynamic sampling/commit preflight detects it; stale stock cannot authorize debit. |
| Return is fragmented, connection drops, or delta parent is lost. | Correct framing; pending action recovery; explicit resync; no duplicate action. |
| Materialization partly succeeds, then is canceled. | Exact completed steps/compensation and retained materials; player structures untouched. |
| Output is merely moved or produced from one manual batch. | Witness distinguishes stock movement/temporary production from the declared automated function. |
| Task reaches its declared completion. | Native world return closes its reached layer; leftover improvements are carried, no automatic generic growth. |
| User stops; backend/game reloads later. | Task suspension and lineage recover; no action until authorized; completed steps do not execute again. |
| Cold plugin session / relocated installed bundle. | Contract and complete value ports resolve to actual importable native executor; no sender-path fallback or manual grep. |

Measure per identical scenario/window: RCON handshakes and commands, full scans
versus affected scans, entities queried, transmitted bytes, full/delta resyncs,
agent tokens/tool calls, proposal/conflict/retry counts, p50/p95 bridge latency,
goal-to-functional-production game ticks and wall time, and actual output rate.
Separate connection, scan/export, transport, model/recovery and robot/production
waiting costs. Identical simulation speed, mod state, initial inventories,
research, goal and recorded player edits are required for a comparison.

Acceptance requires equal declared state/consequence precision, no omitted
required dependencies, one steady-state connection per authorized world bridge,
no unchanged full topology rebuild on each routine read, and lower measured
transport/model-mediated work than the manual baseline. No numerical speedup is
claimed before measurements exist. Tiny-world delta overhead may exceed a full
frame; choose the measured transport representation without altering semantics.

### 6.11 Open implementation ports and planning close

- Bind requester/filter/control operations to the installed Factorio API and
  actual prototypes; prove configuration readback and save persistence.
- Complete player/robot-edit attribution and uncovered topology relations;
  retain unknown ancestry and fallback reconciliation explicitly.
- Define executable goal/metric/window values for each trial; green science is
  one witness task, not the only supported recipe or a hardcoded policy.
- Determine current model coverage/parent heads before implementation; the
  observed generic source item is provenance, not a completed Factorio domain
  successor. Keep system/domain comparison typed rather than structurally equal.
- Connect/deploy native bridge imports, ENGINE executors and catalogue/forms;
  the planning carrier check does not discharge these missing edges.
- Reanchor this dated successor specification and then return every later
  implementation/test/world consequence. Do not consume the earlier plan ticket
  as if it already contained the finished appended specification.

Planning completion: this source-bound specification, incremental build order,
interfaces, enforcement rules and acceptance matrix are recorded. The Factorio
world remains saved/stopped. Implementation, live validation, model updates and
installation remain separate future authorized actions.

## 7. Authorized implementation return — 2026-10-11

The user subsequently authorized implementation with "execute plan" and resumed
it after a pause. Section 6 remains the dated planning parent. This section is
the actual implementation return, not a retroactive claim that planning ran.

### Implemented source and candidate bundle

The existing resident recurrence, mod, bridge, and declared PIE invocation path
were extended. No independent gameplay controller was added.

| Phase | Actual implemented layer | Remaining qualification |
|---|---|---|
| 1 | Closed task/operation protocol; durable goal, target IDs, authority and action budget; task identity immutable except disposition; recoverable operation identity before RPC. | Broader control/research/deconstruction step types remain unsupported, not invented. |
| 2 | Individual player-edit registry; repair-first typed cells; target/purpose policy before native dispatch; duplicate selected recipe assemblers refused. | Complete robot/inventory edit attribution remains outside observed coverage. |
| 3 | Native bounded BLUEPRINT/REQUEST_ITEMS steps; current configuration read-set preflight; ownership and authority checks; real request-slot API/readback implementation; idempotent operation/status return. | Positive requester configuration and automated logistic supply have not passed a live test. The current save has no available logistic robots. |
| 4 | One retained connection/session; exact FULL/DELTA reconstruction and gap resync; definition cache with dynamic research/recipe-enabled readout; spatial topology candidate index; complete exported dependency cone. | Periodic reconciliation still scans the world. No claim of complete event-only topology maintenance or matched gameplay speedup. |
| 5 | Per-target counter/input-window returns; finite initial-batch rejection; configuration/player-edit invalidation; retained target witnesses; all admitted targets must return before task close; pending/action budget restart recovery; unresolved cuts stop instead of repeatedly proposing. | Counter/input-arrival fixtures do not independently prove the provenance of every incoming item. Genuine automated production and operation-specific functional save/reload qualification remain live gates. |
| 6 | Bundled bridge, array and mod closure; source-declared native CLI form; existing declared-operation adapter reaches the bundled world executor; code roots are separate from receiver state; runtime heartbeat explicitly excluded from source dependencies. | A fresh full task/build run and fully automatic ENGINE stage scheduling remain unqualified. ENGINE stage calls still carry/record supplied results; they are not an autonomous world controller. |
| 7 | Real saved-world derivative tests: exact full/delta and warm catalogue, immutable authority/budget, actual logistics-prerequisite refusal, duplicate submission, suspension, save/reload with one debit, deployed source-bound adapter world read. | Accepted native Qwen repair, positive logistics, sustained automated production, matched performance, installation/enablement remain open. |

The model-facing transport is:

\[
\text{full retained field}
\rightarrow (\text{mandatory target/task},\text{exact section manifest})
\xrightarrow{\text{bounded exact page requests}}
\text{guard face}
\xrightarrow{\text{warden on full field}}\text{native operation or returned obstruction}.
\]

Every source section remains retrievable; the view explicitly declares partial
coverage. Exact page bytes/read requests are retained in face provenance.
Full field bytes are retained under the receiver receipt directory's
`field-sources/`, not merely named by a digest. Unread rows are not interpreted
as absent. Oversized inputs/rows, stale source IDs and exhausted read budgets
return a located failure without truncating data or producing a world action.

Host defaults are 8192 input tokens, four exact page reads, and 30 seconds for
the whole guard emission (not a new timer per read). The native CLI exposes
these settings. Q_sys and Q_dom remain separate adapters/faces; the warden
retains the original full cell. Neither a page nor a generated face supplies
new world evidence.

Per-target close is conjunctive over the task's admitted targets. A removed,
missing or edited target cannot be covered by another target's successful
counter window. Completed target interfaces are retained and skipped until
their configuration/player/feeder interface changes. Observed local task
completion suspends further world task authority via the existing suspension
port. This is a durable stop disposition, **not server-certified production or
a core/persistence promotion**. A lost reply retries suspension, not the action.

### Reproducible witnesses and exact limits

Tests:

- `Fin/tests/test_resident_array.py`: 26 deterministic fixtures plus one opt-in
  isolated real-game test; player repair, task immutability, source retention,
  multi-target closure, refusal versus lost reply, input/counter witness,
  interrupted recovery, stop, fragmented framing, delta resync and catalogue.
- `Fin/tests/test_qwen_guard.py`: 13 boundary tests, including exact paging
  beyond former caps, stale/oversized rejection, page-request/action separation
  and tokenizer budget enforcement before generation.
- `Fin/tests/test_factorio_field.py`: four typed-field tests.
- `Fin/codex_plugin_pie_host_v0_1/tests/test_plugin_bundle_v0_1.py`: 13 tests,
  12 executed and one optional cold-backend test skipped in this pass.

The real-game test is explicit opt-in through `FIN_ASSIST_LIVE_TEST=1`.
`FIN_ASSIST_QWEN_TEST=1` additionally loads the actual current bootstrap adapter
pair for a **non-actuating** model trial. `FIN_ASSIST_BUNDLE_ROOT` selects the
candidate bundle for the actual declared-operation adapter/worker/CLI test.
The test uses a recoverable copy of `Fin/factorio/runtime/saves/fin-live.zip`,
an isolated runtime/mod directory and ephemeral private RCON credentials.
It does not grant resources, unlock research or modify the original save.

Retained reports:

- `runs/factorio_player_assist_acceptance_v0_1/latest-witness.json` names the
  immutable timestamped run, its full/catalogue source frames and actual returns.
- `runs/factorio_player_assist_bundle_v0_1/plugin/BUNDLE_MANIFEST.json` binds the
  candidate's exact files/hashes. This is **not an installed successor**.

The observed initial Qdom request changed from 635347 characters to 9496
characters with the same full source retained. The measured model inputs were
848 tokens for Q_sys and 4033 for Q_dom. The actual Qdom trial returned
`NO_ACCEPTED_FACE`: malformed JSON, with invalid proposal values also visible
in the retained raw decode. No repair operation was dispatched from that trial.
Passing the enclosing transport test does **not** turn that model failure into
an accepted action or production qualification.

One paused-world transport pair measured approximately 307 KB for FULL and
211 bytes for the unchanged DELTA. This is a byte/latency sample, not a
matched gameplay benchmark. The world export retained 302 entities/306 edges;
no export omissions were reported. The real native logistics request returned
its missing network/available-logistic-robots prerequisite, and the same task,
operation and single debit survived save/reload. The original save SHA-256
remained `3c2b3925c762aefa4f2e38f4dd2e5b05627b2ccd8ab54b592735d387fcd1f024`.

### Resume boundary

Build/verify the candidate with the existing
`Fin/codex_plugin_pie_host_v0_1/tools/build_plugin_bundle_v0_1.py`.
Native entry point: `PIE_v2.0.Fin.factorio_factory.run_factory::CLI`, recovered
from the bundled operation catalogue, with exact `arguments.argv`.
Use `--password-file` for receiver credentials, `--state-dir` for durable
writable receiver state, `--task-file` for the filled existing task schema and
an explicit cycle/stop boundary. `--observe-only` performs no model load or world
action. Do not substitute defaults for a goal or insert secrets into receipts.

The implementation is saved and the protocol/transport/deployment layer is
witnessed. The full update is **not yet acceptance-complete**. Do not install or
enable it as an autonomous player assistant until the remaining native proposal,
logistics, function/persistence and matched live acceptance gates actually pass.
No core successor or trained-model successor was promoted by this work.

## 8. Test-based incremental update plan — 2026-10-11

Status: **planned, not executed**. This section answers the request to find a
measured operating boundary between the current Qwens and Codex orchestration.
It continues sections 6–7; it neither replaces the native recurrence nor
qualifies the unfinished autonomous player assistant. This planning action
changes only this document. Model runs, runtime changes, training, installation
and successor promotion have not occurred here.

### 8.1 Fixed referent and failure separation

Use the immutable saved-world run
`runs/factorio_player_assist_acceptance_v0_1/1791712272209671100/`, not a moving
`latest-witness.json` as the experiment parent. The inspected latest report has
SHA-256 `ecf9d0b3a51ba1f668e7c58e71d621c3a7540830362ad4f3384a9fac469924eb`.
Its actual Qdom trial returned `NO_ACCEPTED_FACE` with malformed JSON and an
invalid `recipe-laws` entity proposal. Other retained trials are separate
observations, not the same decode. The source prompt also contains literal
action-slot placeholders such as `actual prototype`. These observations do not
isolate the model's reasoning limit.

Freeze actual source bytes and hashes for the field, catalogue, task, adapters,
tokenizer, role prompts, paging/decoder, warden and operation schema. Retain the
full field even when presenting a small target-specific view. Bind one existing
player-machine obstruction and its actual prerequisites; do not quietly change
the scenario to one with available logistic robots.

Label each failed boundary independently:

| Boundary | Test / resulting update pressure |
|---|---|
| Encoding | Complete JSON, correct shape/dimension/role, no placeholder values. Malformed output is not a reasoning verdict. |
| Grounding and reads | Exact prototype, entity, recipe, position and source version; needed page retrievable. Unread state is not absence. |
| Local inference | Proposed repair addresses the observed obligation; unsupported/blocked alternatives return their actual obstruction. |
| Authority and execution | Independent guard roles, full-field warden, native preflight and exact configuration return. Acceptance here is not production. |
| Function and continuity | Sustained target production with supply provenance, human-edit rebase, restart and stop. Saved configuration alone is not function. |

Retain multiple failure labels when several boundaries fail. A failed upstream
boundary means downstream capability was **not tested**, not that it failed.

### 8.2 First increment: replay fixture and mechanical controls

1. Extract a replayable `CellProblem` from the immutable full/catalogue frames
   through the existing field/task constructors. Record the chosen target,
   obligation, task values and every supplied row. Confirm it reproduces the
   current role projections before changing their presentation.
2. Add deterministic positive and negative controls for the current protocol:
   valid native repair packet, unsupported prototype, wrong hypothesis
   dimension, duplicate player line, stale configuration, unavailable logistics
   and missing source page. Authored controls test the checker only; label them
   as fixtures, never Qwen output or world evidence. A legal proposal need not
   be unique: retain admissible alternatives and unresolved cases.
3. Record one unchanged-bootstrap replay with actual raw role decodes. Reproduce
   a boundary failure if present; do not require an identical decode across
   time-limited runs/hardware. Separate model loading, tokenization, generation,
   paging and deterministic checks in the timing report.

Gate: source-bound replay and checker controls work, original save unchanged,
all negative controls rejected at their declared boundary. If these fail, fix
that harness/contract edge before attributing anything to Qwen capability.
Initial implementation slice: `qwen_guard.py`, `guard_array.py`,
`factorio_field.py`, `test_qwen_guard.py`, `test_resident_array.py`, this plan.
Admit no more than six exact files per later cell; admit new replay artifacts
explicitly rather than treating the entire runs directory as a working scope.

### 8.3 Second increment: isolate the interface burden

Compare old and candidate interfaces on identical replay inputs and weights.
First candidate: replace action-shaped placeholder values with explicit typed
ports and source-grounded value bindings. Do not combine this with a change in
model size, training, task, timeout, paging policy or warden rules.

If full-face serialization remains the blocker, test a separate compact
proposal interface or supported constrained decoding as the next candidate.
The deterministic adapter may carry known cell/task identities and serialize
already supplied typed values. It must not invent hypotheses, predicted world
values, geometry, claims or success to make a small output appear complete.
Required mathematical faces need a source-backed reconstruction contract; an
unfilled semantic port remains unfilled. Keep raw output and adapter-produced
fields distinguishable. This interface is proposed, not currently implemented.

Gate: candidate improves measured encoding/grounding over its unchanged parent
without weakening checks or silently completing the model's reasoning. Reject
an apparently better interface if its host adapter is actually solving the task
unreported. Do not replace malformed output with a Codex answer and score it as
a Qwen pass.

### 8.4 Increasing local burden: measure, do not assign roles by guess

After the interface gate, hold the underlying obstruction and correctness
boundary fixed while increasing what the domain proposer must supply:

| Level | Qdom's tested work | What is provided / retained |
|---|---|---|
| L1 | Select a grounded candidate, ask for a missing binding, or return an actual prerequisite. | Small source-derived candidate family with exact contracts; generation and screening provenance retained. This tests selection, not generation. |
| L2 | Bind parameters for one declared native operation. | Operation schema and exact world/prototype ports; model still supplies the nontrivial parameter choices. |
| L3 | Compose two bounded operations in the required dependency order. | Same task and operation family; typed intermediate/read-set compatibility checked. Two operations, not merely two labels. |
| L4 | Recover the local repair and required reads from the wider paged field. | Exact manifest/read ports and full retained field; no preselected repair supplied. |

Qsys remains a separate system/history proposal face. Test its actual role and
consistency separately; a small valid system JSON object is not proof of useful
system reasoning. It never grades Qdom or executes. Final paired acceptance
uses the existing harness and deterministic warden on the full field.

No L1 candidate library is declared fundamental. Candidates must have existing
contract/mechanism ancestry or a separately tested construction path. Their
selection can be a useful measured workload without being the whole generator.
If candidate recovery is itself unavailable, report that port; do not invent
an arbitrary menu and claim it is PIE's recovered necessity.

Screen each level first on three contrasting cells: reachable player repair,
blocked repair, and changed/missing binding. Include a permuted presentation
with unchanged identities to expose dependence on row order. Baseline and
candidate share input/source versions, decoding settings and hardware; report
timeouts as outcomes. A pilot cell permits at most twelve paired guard
invocations, each retaining the existing 30-second whole-emission/8192-token/
four-page-read bounds. Stop the batch at its budget; no indefinite retries.
Model loading and native harness overhead are measured separately.

Only a promising level proceeds to at least twenty distinct held-out cells,
covering repairs, prerequisites, player edits and missing information. Freeze
those cases before adapting to them; later revisions use a new holdout or mark
results as development-set reuse. Repeated greedy decodes of one prompt are
not independent successes. Publish per-case outcomes, not only a mean.

Initial host acceptance target: at least 19/20 correct, grounded outcomes under
the declared latency budget and zero authority, wrong-target or unsafe-dispatch
violations; required negative controls must all pass. This is an engineering
target for this update, not a PIE invariant or statistical proof of reliability.
A correct abstention on a blocked case counts separately; abstaining on every
reachable case cannot qualify a useful proposer. Report reachable-action
coverage, conditional correctness and cost separately. No universal reasoning
ceiling is inferred from failing this particular schema/domain/interface.

### 8.5 One evidence-selected update, then compare against its parent

For every increment preserve:

\[
U_{n+1}=U_n+\delta e_n,
\qquad
\delta e_n=\operatorname{SmallestSupportedRepair}(\text{observed boundary failure}).
\]

The edge might be a prompt port, deterministic binding, schema adapter, page
presentation, budget or proposer workload. A weight/training change is a
separate branch with explicit authority, frozen parent and its own evaluation;
it is not the first response to malformed JSON. Do not change several edges
and then claim one caused improvement.

Compare unchanged parent and candidate on the same source-bound cases. Retain
raw decodes, page requests/bytes, adapters/inputs, generated-token counts,
syntax repairs, checks, abstentions, wall times and Codex interventions. Emit
an immutable result identifying `QWEN_PROPOSED`, `DETERMINISTIC_BOUND`,
`CODEX_ORCHESTRATED` or `WORLD_RETURNED` for each consequential field/action.
Bind hashes/parents to the existing receiver-owned receipt/memory surfaces;
do not infer executable roots from the receipt directory.

Run incident regressions plus the existing role/authority, player-repair,
finite-batch, multi-target, pending-recovery and durable-stop canaries. Reject
or reopen a failed candidate; retain its trace as ancestry. Source/interface
changes invalidate incident evaluations and cached applicability, not unrelated
history. Cached applicability never substitutes for fresh stock/configuration
preflight. Accepting a tested source increment is not model or core promotion.

### 8.6 Measured allocation, live slice and stopping

For interface version \(v\), define the provisional local boundary:

\[
k^*(v)=\max\{k:\text{levels }1..k\text{ pass the declared held-out gates}\}.
\]

This is a scoped empirical workload boundary, not a claim about all Qwen
capability. If no level qualifies, retain an explicit unqualified port rather
than deploying a fiction. Additional capability may live outside this ladder.
Codex can take novel/wider orchestration; the current qualified local level
goes to Qwen; observation, serialization, bookkeeping and execution remain in
the existing deterministic runtime. Treat that division as a candidate until
a matched trial measures both task success and total cost, including Codex
tokens/tool calls and recovery, not just Qwen latency.

After offline qualification, perform one live vertical slice on a recoverable
saved-world derivative: finish an existing player structure, native readback,
actual sustained function, player-edit handling, save/reload and stop. Preserve
the task's real logistics prerequisites; do not spawn items, unlock research,
hand-transfer stock or replace the original save to manufacture success.
Close only the layer actually witnessed. Then extend to a second target or
larger recipe dependency—not the whole factory in one jump. Rebuild the bundled
executor/source closure and retest relocation only for accepted source changes;
install/enable only after section 6's remaining live gates pass.

Continue when an observed unmet obligation has a named same-authority next
test/repair inside the batch budget. Stop/report when the bounded batch ends,
required bindings/authority are missing, the current goal closes, or the next
change would need new authority. Carry wider improvements and unqualified
levels without automatically executing them. A new human edit/source revision
reopens only the affected experiment or target.

First implementation action, after authorization: add the immutable replay and
mechanical controls in 8.2. Produce its result before choosing the interface
repair in 8.3. The final sweet spot remains **unmeasured** until these trials run.

## 9. Incremental calibration return — 2026-10-11

The user authorized execution of section 8. The first replay/interface pilot is
implemented and measured; the full plan is **not acceptance-complete**.

### Implemented and retained

- `Fin/tests/test_qwen_guard.py --calibrate` reconstructs actual cells through
  the existing field/task constructors from the immutable saved full/catalogue
  frames. Explicit replay tasks are labeled authored bindings, not saved facts.
- Nine mechanical controls separate schema, identity/dimension, prototype,
  player-line duplication, stale configuration, missing pages and actual saved
  logistics prerequisites. They do not execute or certify production.
- Qwen diagnostics retain prompt identity, actual device, tokenization,
  generation and scoring times, generated token IDs/probabilities and failed
  page access. Failed output is retained rather than silently converted into a
  successful guard face.
- Typed action-port schemas were tested as an opt-in candidate. The original
  default remains active: the candidate did not pass the measured gate.
- Smaller choice and request-value probes are separate, non-actuating test
  interfaces. They leave hypothesis, prediction and other full-face ports open.
- Later receipts freeze input bytes and source snapshots, not hashes alone.
  Earlier pilot reports retain source hashes, exact prompts and actual decodes,
  but did not all freeze the complete test-harness source bytes. Do not falsely
  equate those earlier receipts with a complete self-contained source snapshot.

All reports are separate files below `runs/factorio_guard_calibration_v0_1/`:

| Condition / report directory | Actual result | Interpretation boundary |
|---|---|---|
| `baseline_20261011_01` | Both role faces incomplete at the nominal 30-second setting. | No downstream reasoning/world qualification. |
| `instrumented_20261011_01` | Qsys: 833 input tokens, 65 generated tokens in 30.58 s; Qdom: 4016 input tokens, 11 generated tokens in 30.08 s; actual device CUDA. | Device/timing observations, not a proven cause of the slowdown. |
| `typed_ports_20261011_01` | Both faces incomplete; Qdom: 4337 input tokens, one generated token in 55.77 s. | Larger schema did not improve acceptance. `max_time` was observed to be soft, not a hard wall-time bound. |
| `local_choice_20261011_01` | Four valid JSON choices in 0.50–0.86 s; 3/4 match the authored probe's expected choices. Reordering affects the blocked case. | One observed case, two authored counterfactuals and an order control; not four independent world successes. Preflight-versus-dispatch policy interpretation also needs sharper binding. |
| `local_choice_guided_20261011_01` | Four raw integer scalars instead of the declared object; zero accepted packets. | Additional guidance was not an improvement. No silent wrapper repair. |
| `base_control_20261011_01` | Diagnostic adapter ablation also fails the declared local gate. | Does not establish the adapter as the sole cause; no model/role was replaced. |
| `request_ports_20261011_01` | Three real-machine inputs produce malformed envelopes; source-relevant item/count literals appear. | The probe's permissive stopping rule could stop at an inner object; this was corrected in the next condition. |
| `request_ports_strict_20261011_01` | Entire-object stopping retains complete actual outputs; still no valid request JSON. Times: 2.45 s, 1.31 s, 1.30 s. | Schema failures remain; no native operations were submitted. |
| `value_recovery_20261011_01` | Finite typed recovery of those retained raw outputs matches all three observed shortage sets. | **Value ports only**, not full guards, recovered necessity, native authority or production. |

### Positive scoped construction

The host supplied `REQUEST_ITEMS` as the operation for this binding experiment.
Qdom supplied literal item names and quantities. The finite decoder
`recover_request_value_ports` recovers only explicit `name`/`count` pairs,
preserves every literal/conversion span, normalizes exactly integral numeric
values such as `3.0 -> 3`, and retains enclosure punctuation as residue.
It rejects extra semantic text/fields, duplicate names, nonintegral/nonpositive
counts and oversized values. It has no authority to fill other semantic ports.

\[
\text{host-bound operation + small observed port input}
\xrightarrow{Q_{dom}}\text{actual value literals}
\xrightarrow{\text{finite typed recovery}}\text{partial proposal ports}.
\]

Retained recovery receipt:
`runs/factorio_guard_calibration_v0_1/value_recovery_20261011_01/recovered-ports.json`.
Recovered development cases: assembler 6192, `iron-gear-wheel:2, pipe:3`;
assemblers 6754 and 6768, `copper-cable:3` each. These match the actual saved
shortages. The decoder does not receive or substitute these expected answers;
the separate checker compares its recovered literals to the source obligations.

This establishes a useful **development witness for one narrow transport/binding
component**. It does not establish 19/20 held-out reliability, a general Qwen
capability ceiling, a qualified L1/L2 proposer, or readiness to wire a partial
packet past the existing full-face warden. Trivial forced bindings may be better
performed deterministically without Qwen; their successful recovery does not
prove that model inference adds value in every such case.

### Tests, stopping and next gate

`test_qwen_guard.py`: 22 tests pass, including immutable replay, source-byte
snapshots, role separation, typed ports, strict probe stopping, exact numeric
recovery and refusal to repair semantic content. Existing resident regression
file: 26 executed tests pass; its optional live-game test is skipped here.
This pass runs no Factorio process/world action, changes no model weights or
active model manifest, and does not install a plugin successor. Original save
hash remains `3c2b3925c762aefa4f2e38f4dd2e5b05627b2ccd8ab54b592735d387fcd1f024`.

The pilot spent 24 individual model emissions (six full-role, twelve choice and
six request-value emissions), conservatively the original twelve-pair budget.
No further model retry is authorized by residual possibility alone.

Next increment: freeze a sharply typed local work-unit contract, evaluate fresh
held-out port/candidate cases, and derive/test the missing full-face composition
without inventing its semantic fields. Keep deterministic prerequisite checks
outside Qwen grading authority. Only after those gates may the existing paired
warden/native executor receive the result. Higher-burden composition, genuine
automated logistics/function, matched performance and deployment remain open.

## 10. Syntax-isolated local selection increment — 2026-10-11

Continuation parent: section 9, transaction
`pie-tx::a79a8f1d2f1d787768e4ffd5`. Current transaction:
`pie-tx::17b290af355d783cbb8c4ccf`; ENGINE:
`pie-engine::fc89cd52c03ce610335cefe9`.

### Construction and fixed boundary

`FiniteResponseConstraint` is an opt-in token trie over every explicitly
declared serialized response. Its inputs are the tokenizer, complete response
language and prompt length. **State, prerequisite truth and expected answers
never enter the trie.** It checks exact tokenizer round-trip, bounds the finite
language and rejects an escaped prefix. A syntax mask constrains serialization;
it neither certifies reasoning nor chooses the correct branch. Runtime full-face
emitters do not enable it implicitly.

The existing calibration surface now has `--selection-trial`. It freezes the
work-unit corpus, immutable input bytes and source snapshots before model load.
All consequential raw outputs, timing, generated tokens and masked-distribution
log probabilities are retained. Masked probabilities are not mislabeled as
unconstrained model probabilities. The trial asks only how to handle an already
supplied candidate **before** native preflight:

\[
\text{unknown required binding}\mapsto\mathrm{OBSERVE},\qquad
\text{known false prerequisite}\mapsto\mathrm{YIELD},\qquad
\text{known satisfied prerequisites}\mapsto\text{candidate for preflight}.
\]

This is an authored, source-bound work-unit contract, not recovered PIE necessity
or a complete repair generator. Native preflight is not dispatch or production.

The frozen numeric corpus contains twenty distinct test work units tied to seven
new machine targets in **one** saved world. Known-satisfied and missing-binding
variants are explicitly authored counterfactuals. The observed world still has
zero available logistic robots. IDs and display order vary without changing
handling meanings. Expected answers are outside the model packet. This corpus
cannot establish twenty independent-world successes or general L1/L2 reliability.

### Actual matched outcomes

No weights, active manifests, timeouts or native warden rules changed.

| Condition | Actual encoding / semantic outcome | Retained report directory |
|---|---|---|
| Unconstrained numeric port, two development cases | 1/2 exact JSON; 0/2 correct choices; 0.50/0.485 s. | `finite_selection_models_20261011_01` |
| Same packets and weights, syntax-only numeric mask | 2/2 exact JSON; 0/2 correct choices; 0.454/0.515 s. Both selected observation despite blocked/ready distinctions. | same matched report |
| Adapter-disabled diagnostic with the same numeric syntax mask | 3/3 exact JSON; 1/3 correct; selected preflight for every case. | `finite_selection_base_20261011_01` |
| Native proposal-kind port instead of arbitrary numeric IDs, Qdom adapter restored | 6/6 exact JSON; 2/6 correct; 0.484–0.859 s. Five `OPERATION` outputs and one `OBSERVE`; no `YIELD`. Both correct cases were the authored ready variants. | `finite_native_kind_20261011_01` |

Each directory is under `runs/factorio_guard_calibration_v0_1/` and retains its
own `report.json`, `frozen-corpus.json`, `inputs/` and `source-snapshot/`.
`finite_selection_frozen_20261011_01` is the pre-inference control snapshot.
Later source refinements are separate snapshots; they do not overwrite parents.
Adapter ablation was temporary and diagnostic only, not a new domain model.
Native-kind screening changed the semantic output port only; its result does
not prove that arbitrary IDs were the sole cause of earlier errors.

\[
\text{valid serialization}\not\Rightarrow\text{correct local selection}
\not\Rightarrow\text{qualified native action}.
\]

The matched syntax candidate failed its semantic pilot, so its twenty-unit
holdout was **not executed**. The native-kind condition used the first three
corpus units as development screening: those units are no longer held-out for
that condition. A later revision must exclude them or label their reuse. The
full twenty-unit acceptance gate has not passed. This is not a measured general
Qwen capability ceiling; it is failure of these specific prerequisite-selection
interfaces. No repeated retry is scored as independent success.

### Composition and allocation return

Tests confirm that both `{choice:...}` and `{kind:OPERATION}` remain rejected
by the existing full-face decoder. There is no implicit completion of hypothesis,
predicted world, native operation payload, independent Qsys facet, grading or
execution authority. The existing warden still requires its complete distinct
faces and source/world checks. No partial packet is wired past it.

The tested evidence supports retaining the syntax mechanism as a separately
bounded implementation component, **not** accepting this semantic chooser or
the opt-in prompt candidate for production. Deterministic prerequisites belong
to the existing runtime/native checks rather than Qwen grading authority; the
probe does not replace those checks. Codex still carries broader orchestration.
The qualified local Qwen workload boundary remains unmeasured.

This increment made thirteen actual emissions: four matched, three adapter
ablation and six native-kind screening. It stopped below the twenty-four-call
cap because all candidate semantic screens failed; it did not spend the rest on
the failed candidates' holdouts or weaken the gate. Weight/training replacement
is a distinct branch requiring its own authorization and frozen-parent tests.

Regression return: `test_qwen_guard.py` passes 26 tests; the resident regression
passes 26 executed tests with one optional live test skipped (**52 executed
tests total**). Original save SHA-256 remains
`3c2b3925c762aefa4f2e38f4dd2e5b05627b2ccd8ab54b592735d387fcd1f024`.
No Factorio process/world action, plugin installation or successor promotion
occurred. The overall autonomous-assistance plan remains unfinished.

Remaining development pressure: find/test a useful nontrivial proposal workload
or a separately authorized model-training branch; derive a source-backed full
face composition without inventing its missing semantic fields. Only a passing
development candidate proceeds to a new frozen holdout, followed by native
function, player-edit/restart continuity and matched-cost gates.

## 11. Authorized Qdom current-contract retraining (2026-10-11)

The active Factorio parent is `dual_qwen_v0_1_bootstrap_r3`, not the backend's
separate development-assistant Qwen generation. Inspection of all 693 parent
`Q_dom/face_train.jsonl` rows found 693 `BLUEPRINT` targets and no player-assist,
`OPERATION`, `YIELD`, `OBSERVE` or source-page targets. This identifies a concrete
training/interface mismatch; it does not establish a general model ceiling.

The user authorized a separate Qdom successor. This increment teaches the
**bounded local work unit tested in Section 10**, not a fabricated full guard:

\[
U_{\rm SFT}(Q_{\rm dom}^{\rm parent},D_{\rm authored})
\longrightarrow Q_{\rm dom}^{\rm candidate},\qquad
Q_{\rm sys}^{\rm after}=Q_{\rm sys}^{\rm before}.
\]

The existing native field constructors recover the saved player's target and
recipe obligations. An explicitly authored local contract supplies supervision:
unknown required bindings select `OBSERVE`; known false prerequisites select
`YIELD`; satisfied prerequisites select `OPERATION` **for subsequent native
preflight only**. A second work unit copies/rounds supplied ingredient shortages
into request value ports. Neither response is a complete guard face, a recovered
necessity certificate, executable authority, or evidence of production.

`Fin/tests/test_qwen_guard.py` now exposes the corpus-freeze and matched
successor-comparison conditions through its existing `--calibrate` surface.
`local_probe_messages` is shared by inference and training: the model never
receives the expected-answer object or grade. A finite syntax mask admits all
three declared kinds; it receives no state or correct-answer information.
The current native full-face emitter/warden and active manifest are unchanged.

### Frozen corpus and lineage

`Fin/training/factorio_player_assist_qdom_v0_1/20261011_01/` retains manifests,
source/parent hashes, immutable saved inputs, and source snapshots.

| Split | Contents | Recipe groups |
|---|---|---|
| Train: 80 rows | 54 handling rows, 18 request-value rows, 8 historical parent **training** faces for rehearsal | offshore-pump, electronic-circuit, iron-gear-wheel |
| Held: 24 rows | 20 handling packets, 4 observed request-value packets | copper-cable, inserter, automation-science-pack |

Target-machine and recipe groups are disjoint across the new splits. The held
packets have four machines and three recipes, **not twenty independent worlds**:
all source observations come from the one retained world. Ready/missing/zero-
network variants and altered shortage quantities are labeled authored
counterfactuals, not measured world states. No authored record is placed in the
certified-trajectory ledger or represented as newly world-certified training.
Historical rehearsal is selected from the parent's training split, never its
held split. Previously screened targets 6192 and 2359 belong to development,
not the new held set.

Corpus manifest SHA-256:
`e8fffcb8104237d35b1fe034a4f7078254b0c71281c76b60f44d450dd130ea96`.
Held JSONL SHA-256:
`743f76d872f1f0a1be1269a427afd3235b8297eb050b0e4ec3cd0287e27c2377`.
Tokenizer preflight preserved all questions and answers: maximum 1632 train
tokens and 412 held tokens within the declared 2048 window; zero truncations.

### Separate training and comparison

The existing `Fin/tools/train_qwen_guard_face_sft_v0_1.py` trains assistant
tokens only, using 96 optimizer steps, batch 1, accumulation 2, learning rate
`1e-4`, seed 11. Recoverable checkpoints are saved every 24 steps. Supported
CUDA bf16 is used; the safe fallback is float32. Fresh-output checks forbid
parent overlap and reusing a run directory; non-finite loss, gradients or
weights stop final successor saving. Resume also writes a new output root.

Candidate output:
`Fin/models/factorio_player_assist_qdom_v0_1/20261011_01/Q_dom/`.
Protected parent weight SHA-256:
`ab556d6877865d3ccbf3f1a1ce9ffd8da6d755bbacca5541625a2d707a67dcb6`.
The training schedule/gates were fixed before inspecting held inference.

Matched comparison uses identical frozen packets on parent and successor,
greedy unmasked and syntax-masked handling, plus unmasked request-value output.
It retains raw text, token IDs/log probabilities, timings and exact checkpoint
identities. The partial work-unit gate requires at least 19/20 correct masked
handling results, no false-ready result, all four exact request-value outputs,
and the existing 30-second handling budget. Separately, teacher-forced loss on
eight historical held faces checks regression (at most 20% above the parent).
Teacher-forced loss does not qualify full-face generation.

There is **no automatic activation**. Qsys, parent Qdom, the active manifest and
the original save are hash-protected. Full distinct-face composition, native
preflight/world consequence and the larger acceptance plan remain subsequent
qualification work even if the partial work-unit test passes.

Implementation regressions: 30 guard tests passed; resident tests passed 26
executed tests with one optional live test skipped (56 executed total).
Training/comparison consequences are recorded below only after they finish.

### Saved pause point

User requested **pause** after training, before held inference completed.
The 96-step run finished and saved candidate adapter SHA-256
`84b0ae14658c4a54f3547fd9f4a60a6bec7ad2b03a2a199113480e3fac624797`;
training receipt SHA-256
`9da6bdf14c17421f493af3c4f3aa2f3c8140547a19d53a9fc3902480d4002435`.
Teacher-forced loss on the trainer's first 16 held rows changed from
`0.3333709603` to `0.0024562925`. **No held generation qualification follows
from that loss.** Checkpoints 24/48/72 and final weights are retained.

The comparison's first attempt (`qdom_retraining_comparison_20261011_01`)
failed before emitting: the standalone model lacked the shared-adapter lock
expected by the calibration helper. The binding was mechanically corrected to
the existing adapter-switching emitter and tested. The second attempt
(`qdom_retraining_comparison_20261011_02`) stopped before emitting at the strict
check that regenerated inference messages match the frozen messages. Both
partial reports are retained; neither contains a held model output. The next
authorized continuation must recover the **exact frozen prompt serialization**
rather than regenerate it with a different dictionary ordering. Do not retrain,
alter held labels, overwrite either attempt, or claim held success.

Latest regressions: 31 guard tests passed and 26 resident tests passed (one live
test skipped): **57 executed tests**. Training/test processes have completed;
no comparison or training is left running. No active model, parent weights,
Qsys, native world or original save was changed. ENGINE
`pie-engine::d91e33ad66ebc88c4b59c869` remains at `select`, with this unfinished
comparison retained. Resume only on user authorization.

### Resumed matched comparison result

The user authorized continuation. The second stop was caused only by JSON object
key order: the reloaded packet was semantically equal to the frozen packet, but
regenerating its text changed the token sequence. The comparison now replays the
retained two-message prompt byte-for-byte after checking that its system contract
is unchanged and its user JSON decodes exactly to the held packet. It never
reconstructs the expected answer. A regression test covers this serialization
boundary. No corpus row, label, schedule or model weight was changed.

The completed comparison is retained at
`runs/factorio_guard_calibration_v0_1/qdom_retraining_comparison_20261011_03/`.
Report SHA-256:
`f6c5a120aab270568bc0b6702fef1d12d40893eaa1f18c26f3ed7bf328a192c4`.

| Model | masked handling | unmasked handling | false-ready (masked) | exact request ports | historical held teacher loss |
|---|---:|---:|---:|---:|---:|
| Frozen parent | 5/20 | 11/20 | 8 | 0/4 | 0.2004217068 |
| Qdom successor | **20/20** | **20/20** | **0** | **4/4** | 0.2214220166 |

Both predetermined gates pass: the bounded partial work-unit gate and the
historical-loss regression gate. All raw decodes, token scores and timings are
stored in the report. This is strong evidence that the earlier failures were a
training/interface mismatch for this exact work unit, not a demonstrated
Qwen-0.6B capability ceiling.

The certificate boundary is unchanged:

\[
\text{held local contract PASS}
\not\Rightarrow
\text{full guard/pair PASS}
\not\Rightarrow
\text{native world qualification or activation}.
\]

The active manifest remains SHA-256
`3b46d0df8ab104da4f240ece19c68251c924229fa55aaf83ff5500a70ca3aab5`;
parent Qdom, Qsys and the original Factorio save retain their recorded hashes.
The candidate remains separate and unactivated. Latest regressions: 32 guard
tests passed and 26 resident tests passed with one optional live test skipped
(**58 executed tests** total).
