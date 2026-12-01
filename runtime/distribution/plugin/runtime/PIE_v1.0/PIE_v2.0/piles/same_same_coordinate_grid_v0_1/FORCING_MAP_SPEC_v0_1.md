# Forcing-map refinement of the same-same coordinate-grid pile

Status: **PIE_INFERENCE_FROM_USER_PRESSURE_AND_RETAINED_ANCESTRY**.
This is a contract within `same_same_coordinate_grid_v0_1`, not a second pile,
new runtime or certification of an implemented forcing map.

## 1. Two faces of the same cache

\[
\text{construction: }G_{\min}(c)\to\tau_c\to\mathcal L,
\qquad
\text{runtime: }C_X\to\operatorname{Recover}(\mathcal L,C_X)\to\tau.
\]

Construction explains where a realization came from. Runtime recovers why an
existing realization is applicable or necessary now. A cache entry is therefore
not just a successful output, a tool name, or a signature-to-script shortcut.

Use `D_i` for the user's forcing trace `Pi_i`; reserve `Pi` for a projector.

\[
\ell_i=(\operatorname{id}_i,\tau_i,C_i,\mathcal D_i,
        \Xi_i,\operatorname{Dep}_i,\operatorname{Cert}_i,\rho_i),
\qquad \mathcal L=\{\ell_i\}.
\]

`tau_i` may be one operation or an ordered composition. Its identity binds a
mechanism and description to their ancestry. `C_i` retains typed admission,
input/output ports, requested consequence, scope, invariant, and breaking
boundary. `D_i` retains the admitted premises, elimination/ablation witnesses,
survivor resolution, and the ordered derivation that made the operation appear.
`Xi_i` links the actual source/derivation/return receipts. `Dep_i` identifies the
contract, implementation and interface versions on which that claim depends.
Certificates keep their original scopes. Residue is retained, not relabeled
as solved merely because a compact entry exists.

## 2. World state and input are separate

\[
\mathcal W_t=\text{active derivation field and admitted invariants},
\qquad R=(R_{\rm formal},R_{\rm context},\rho_{\rm unencoded}).
\]

The request is a demand/notion/limit/comparison, not a replacement for the active
world state. Its formal expression and source-linked context are partitioned;
untranslated content remains explicit. An equation alone does not silently
inherit everything the surrounding discussion intended.

\[
(\mathcal W_t,R)\xrightarrow{\rm admit,Sort_2,pullback}
(\Gamma_X,C_X,\mathcal U_X,\Xi_X,\rho_X).
\]

`Gamma_X` is the admitted current premise set. `C_X` is the recovered obligation.
`U_X` is the declared alternative fiber of tools/compositions at this aperture.
It carries its coverage boundary: a local cache is not the universe of possible
methods. This contract does not introduce a new prose-intake implementation.

## 3. Recover the forcing relation, not a nearest tool name

For a cached trace, recover the source-to-current transport `T_iX`:

\[
\Gamma_X\vDash T_{iX}(\Gamma_i),\qquad
\widehat{\mathcal D}_i=T_{iX}(\mathcal D_i).
\]

This means the current premises discharge the transported trace premises.
The transport must preserve the declared invariant, ports, gauge and scope;
otherwise its missing edge is residue. The admission and consequence portions
of `C_i` are checked against the current state and obligation separately.

The recovered survivor fiber is:

\[
K_X=\mathcal U_X\cap\bigcap_{c\in C_X}\operatorname{Sat}(c),
\qquad
\mathcal F_t(C_X)=\{(\tau_i,\widehat{\mathcal D}_i):
  \operatorname{Current}(\operatorname{Dep}_i)\land
  \operatorname{TransportOK}_{iX}\land
  \operatorname{TraceCheck}(\widehat{\mathcal D}_i,\Gamma_X,C_X,\mathcal U_X)
  \land\tau_i\in K_X\}.
\]

`TraceCheck` is an owed executable comparison/recovery contract, not a Boolean
that can be hard-coded true. It must recover which obligation excludes each
relevant alternative, where those exclusions come from, and what survives.

Applicability says an operation survives. Necessity says every surviving
alternative has the required operation/behavior at the declared resolution:

\[
\varnothing\ne K_X\subseteq[\tau]_X
\quad\Longrightarrow\quad
\tau\text{ is forced up to the witnessed }\equiv_X
\text{ within }\mathcal U_X.
\]

`[tau]_X` requires an equal-force/comparison witness; matching names, byte hashes,
past success or coordinate proximity do not supply it. The premise set must be
consistent, and alternative coverage must be adequate to the claimed scope.
No unexamined outside alternatives are silently excluded.

If distinct classes survive, retain their OR and any common forced suboperation.
No arbitrary nearest neighbor, minimum transcript, or unrequested cost function
collapses it. Minimal sufficient premise bases may also remain plural:

\[
\mathcal B_X^\star=\operatorname{Argmin}_{B\subseteq C_X}
\{|B|:K(B)=K(C_X)\}.
\]

Compact recovery reuses the witnessed trace and checks its current premises,
dependencies and scope; it does not repeat discovery or load the full transcript.
On a changed boundary, reopen the affected trace/interface, not the whole repo.

## 4. Compositions carry the parts and the glue

Let a realized operation have typed transition relation `R_tau`. Then:

\[
R_{\tau_b\circ\tau_a}(x,z)
\iff\exists y\,[R_{\tau_a}(x,y)\land R_{\tau_b}(y,z)].
\]

Its recovered contract must discharge the intermediate input obligation and
retain the invariant-preserving interface transport. Its trace is not merely
two tool labels concatenated:

\[
\mathcal D_{b\circ a}
=\operatorname{Bind}(\mathcal D_a,\mathcal D_b,
                       \Xi_{a\leftrightarrow b},C_{b\circ a}).
\]

The known descriptions `Recover o Sort_2`, `Recover o Sort`, and
`Compile o Comp o Rec o Sort_2 o Gen` are composition demands, not universally
certified recipes. Their appropriate recovery face, intermediate ports and
forcing ancestry must be recovered for the current request. A known set of
parts with a missing composition witness is an interface gap, not proof that
new primitive tools are required.

## 5. The coordinate grid's runtime role

Coordinates must locate **conditions, traces, operations and their interfaces**
in the existing field. A chart record retains each dimension's ID, label, type,
source/derivation witness, value convention and gauge; a relation retains its
arity, direction, ancestry and transport witness. Proposed trace/contract
coordinates must be derived from these bindings, not fabricated as word-vector
distances or path/name families.

\[
\text{chart lookup}\to\text{comparable cached contracts/traces}
\to\text{ancestry pullback}\to\text{recovered applicability/necessity}.
\]

Retrieval bounds work; it does not itself force a choice. Zoo packets supply
source-linked measured/observed/known structure where admitted. Matched
cross-lane Hessians compare second-order responses when the obligation demands
that comparison; they are not an automatic similarity metric for every request.
The existing 8-, 7-, 16-axis and sparse-incidence charts remain distinct until a
transition is recovered. This refinement does not invent their global metric.

## 6. Runtime outcomes and missing branches

| recovered state | consequence |
|---|---|
| current trace and realization; requested resolution reached | reuse the existing tool/composition under its contract |
| several distinct lawful survivors | retain OR; request/recover the missing separator if the demand requires one |
| known mechanism, missing applicability/forcing trace | recover its derivation ancestry or carry the exact trace gap |
| known parts, missing composition/interface witness | recover/derive that interface, not new primitives by default |
| no cached realization after a scoped, non-conflicting comparison | carry realization need to existing generation/construction machinery |
| conflicting premises, stale dependencies, or missing transport | retain the conflict/changed boundary and reopen only the affected object |

No automatic child execution follows from recording a gap. A valid close may
retain exterior residue. A cache miss is not evidence of impossibility.

## 7. Existing source support and implementation gap

- Ratio Construendi sections 5-12: typed hyperedges, arity/witnessed force,
  aperture-relative equivalence, negative ablation, minimal bases, history.
- Retained atlas/Sort_2: labeled incidence and bounded ancestry neighborhoods;
  a fresh four-file replay did not recover module-import ancestry.
- Existing `lemma_cache.py`: hash/hex recovery and dependency invalidation of
  **PIE_TOOL_ROUTE_ONLY** certificates. It does not store this forcing-map tuple.
- Theory zoo and cross-lane source/replays: typed source/observable charts and
  matched second-order comparison, not a name-based tool selector.
- `USER_PRESSURE_v0_1.md`: the requested construction/runtime distinction and
  recovery of necessity. This document is its PIE inference, not independent
  evidence that the cache already performs it.

Route certification, recovered forcing/applicability, and execution/world
consequence are different claims. Byte recovery proves the saved bytes are the
saved bytes; it does not certify the current action or its result.

## 8. Completion boundary of this refinement

The existing pile now demands a grid-supported **forcing map over known tools
and compositions**, not a new tool generator as its default runtime. Runtime
implementation, populated forcing traces, derived chart transports and a live
reuse witness remain open. The saved solver checks are small translated
contract diagnostics, not certification of those missing implementations.
