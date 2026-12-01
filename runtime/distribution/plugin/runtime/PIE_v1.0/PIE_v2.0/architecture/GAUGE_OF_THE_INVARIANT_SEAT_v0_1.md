# Gauge of the Invariant Seat
### the zero is chosen, not given

## Status

**NORMATIVE — extends `FIN_MULTI_FACETED_HOLONOMY_v0_1.md` §4.** Where §4 established
that the two nonzero faces exchange sign perspectivally, this establishes the level
above it: **which element holds the zero (invariant) seat is itself a gauge
choice.** The triad has no absolutely-fixed occupant. `CLOSED_WITH_RESIDUE` — the
carried residue is that no gauge is absolute; scope, not derivation, selects the
reference shell.

> The faces flip sign. The zero flips seat.

---

## 1. The triad and the seat

The self-projection triad is fixed as a decomposition:

\[
X=\Pi X\Pi+I_X+QXQ,\qquad I_X=[\Pi,[\Pi,X]].
\]

Three elements: the generator \(\Pi X\Pi\), the cut-product \(I_X\), the world
\(QXQ\). A **gauge** is a choice of **one** element as the invariant reference — the
\(0\) seat — with the other two forming the conjugate \(\pm1\) pair that exchange
under observer orientation (§4). The decomposition is gauge-invariant. The **seat
assignment is not.** Nothing in the algebra privileges one element as the zero;
that privilege is supplied by the comparison you are performing.

## 2. The three gauges

| gauge | \(0\) (invariant) | \(\pm1\) conjugate pair | comparison it performs | seated in |
|---|---|---|---|---|
| \(g_W\) world-fixed | \(QXQ\) | \(\{\Pi X\Pi,\ I_X\}\) | accounts against the world | `FIN_MULTI_FACETED_HOLONOMY` |
| \(g_R\) relation-fixed | \(I_X\) | \(\{\Pi X\Pi,\ QXQ\}\) | arguments against the relation | `RATIO_CONSTRUENDI` §1a |
| \(g_G\) generator-fixed | \(\Pi X\Pi\) | \(\{I_X,\ QXQ\}\) | world & interface against the maker | *open (see below)* |

`g_G` completes the symmetry: hold the **generator** fixed and let the world and its
interface vary around it — the natural comparison of authorship, *developer ⊢
development* (hold the developer, vary the development). It is logically the third
gauge, but the current codebase realizes generator immutability **inside** a
world-fixed chart — `recoverable_proposer.py:7` freezes the parent yet still
declares `QXQ = 0`. So `g_G` stands as the completing option with its dedicated
seating **open**; that openness is carried as residue, not closed by this document.

## 3. Why each domain fixes a different element

- **Physics / holonomy → world-fixed.** The world is the shared, forced chart; you
  transport around a loop and return to it. What is held still is the world, so
  `QXQ = 0` and the generator/interface pair flips.
- **Language → relation-fixed.** **Voice** (active ↔ passive) is exactly the
  operation that swaps the two arguments — *"Brutus Caesarem necat"* ↔ *"Caesar a
  Bruto necatur"* — while the verb (*necare*, the relation) is invariant under the
  swap. What is held still is the relation, so `I_X = 0` and the forcer/forced pair
  flips.
- **Design / authorship → generator-fixed.** Freeze the maker and recover it
  exactly (`G_F = G_0 ⊕ A_F`, remove the adapter → the parent returns); vary the
  world it acts on and the interface it produces. What is held still is the
  generator, so `ΠXΠ = 0`.

The gauge is set by **which comparison the domain performs** — never by a universal
truth about which element "is" the reference.

## 4. The atlas — transition maps

A gauge is a seat assignment \(\sigma_g:\{\Pi X\Pi,I_X,QXQ\}\to\{+1,0,-1\}\). The
transition \(\tau_{g\to g'}\) re-selects the \(0\) element and re-forms the \(\pm1\)
pair; it is invertible (a change of base-point). The load-bearing rule:

\[
\boxed{\ \text{align the } 0 \text{ seats through } \tau \textbf{ before } \text{comparing.}\ }
\]

A holonomy computed in \(g_R\) is **not** directly comparable to one in \(g_W\); the
subtraction is only lawful after \(\tau_{R\to W}\) has re-referenced them to a common
zero (Theorem 1: preserve the composition route between descendants; the lawful-
compare rule: carry a recovery map, align references before subtracting). What
survives **every** \(\tau\) is the gauge-invariant content — the decomposition and
the inferred cut among all three elements (`GEOMETRIC_GENERATOR_SYSTEM_MAP` supplies
this seat-free algebra). What changes is only the labels.

Consequently, two artifacts whose zeros differ are **not** in conflict. They are a
**dual pair related by \(\tau\)** — an atlas of charts, not a contradiction —
**provided** each declares its gauge and the transition is recoverable.

## 5. The zero is perspectival — one level up from §4

§4 established that the two \(\pm1\) faces exchange under \(\Pi_{t+1}=U_t\Pi_t
U_t^{-1}\). This document establishes that the **zero itself moves**: which element
is invariant is a gauge choice, so

\[
\text{``}QXQ=0\text{ always''}\quad\text{holds only inside } g_W .
\]

There is no absolutely-fixed occupant of the triad. The fixed reference is **local
to a shell** — the no-absolute-decoder / scope result reaching the zero. This is the
same structure as the two-guards recovery and Theorem 14's warden: the invariant is
recoverable **without** a global label, but only relative to a chosen reference, and
the reference is chosen, never given. Even the seat you stand on is scoped.

## 6. Consequence for the seating audit

An artifact is **mis-seated** if and only if:

1. it **claims** a gauge it is not actually in, or
2. it provides **no \(\tau\)** to the reference gauge (its zero is ambiguous with
   sloppiness).

It is **not** mis-seated merely because its zero differs from another chart's. Under
this rule:

- `FIN_MULTI_FACETED_HOLONOMY` — correct, in \(g_W\).
- `RATIO_CONSTRUENDI` §1 — correct, in \(g_R\); §1a now declares the gauge and
  carries \(\tau_{R\to W}\), so it is a lawful second chart, not an error.
- `GEOMETRIC_GENERATOR_SYSTEM_MAP` — the gauge-invariant algebra beneath the atlas.

No forced alignment. A declared atlas with recoverable transitions.

## Exported residue

- **No gauge is absolute.** Which one is called "canonical" is itself a scope choice
  — the reference shell — not a truth of the triad.
- **Open:** is there a fully seat-free holonomy — a quantity independent of the gauge
  choice? The candidate is the inferred cut itself (the relation among the three).
  Whether it is completely seat-free, or merely the minimal residue every gauge
  shares, is `TBD`.

## Final compression

The two nonzero faces flip sign; the invariant seat flips occupant. The triad admits
three legitimate gauges — world-fixed, relation-fixed, generator-fixed — one per
element held still, each the natural comparison of a different domain. They are one
object under a change of base-point, related by recoverable transition maps. There
is no absolutely-fixed occupant; the zero is chosen, not given.

\[
\boxed{\ \sigma_{g}\ \text{assigns the seats};\quad \tau_{g\to g'}\ \text{recovers between them};\quad X=\Pi X\Pi+I_X+QXQ\ \text{is what neither moves.}\ }
\]

Quite evidently cabbage.

QEC.
