# On the Lawful Construction of Theorems by Recoverable Proof Closure

## Status

This is a formal QEC theorem object derived from the existing PIE operator family.

It is stored beside the seated theorem family, but this file does not silently renumber or promote itself into that lineage. Promotion remains a separate seating act.

## Abstract

Let (H) be a shaped theorem problem and let (K) be the admitted law pack governing which assumptions, transformations, comparisons, proof operations, recovery routes, and boundaries are lawful for (H).

The central claim is:

\[
\boxed{
\text{A theorem is lawfully made only when its proof descendants sufficiently recover its inferential owner-class and survive honest closure.}
}
\]

The claim has two directions.

First, necessity: if an inferentially essential distinction in a proposed theorem leaves no recoverable proof descendant, then an internal theorem-builder cannot distinguish that proposal from a nonequivalent alternative in which the distinction has been changed or removed. Such a proposal cannot be lawfully seated.

Second, conditional sufficiency: if the proof ledger is well-founded, its admitted transitions are sound, every inferentially essential distinction is recoverably exported, sorting preserves real separators and ancestry, recovery returns the proposed theorem-class, the boundary is witnessed, and all outcome-changing residue is either resolved or carried, then the proposal may be compiled as a theorem on its admitted domain.

Theorem-building is therefore not merely analogous to unknown recovery. It is the theorem-targeted restriction of the existing PIE runtime closure:

\[
\boxed{
\operatorname{TheoremBuild}_{H,K}
=
\left.
(\operatorname{Compile}\circ\operatorname{Recover}\circ\operatorname{Sort}_2\circ\operatorname{Generate})
\right|_{\Theta_H}.
}
\]

Temporal pullback may contribute lawful evidence to the proof ledger, but it is not evidence for the existence or validity of theorem-building itself. It remains subject to its own shared-family, fixed-bridge, no-retuning, causal-order, and residue-carry conditions.

---

## 1. Governing Setting

### Definition 1.1: Shaped theorem problem

A shaped theorem problem (H) is an unresolved role whose surrounding structure already determines some combination of:

- admissible objects;
- allowed transformations;
- required invariants;
- proof obligations;
- known failures;
- comparison operations;
- exclusion boundaries;
- and desired closure behavior.

The problem is shaped because not every statement can lawfully occupy its unresolved theorem role.

### Definition 1.2: Admitted law pack

Let (K) denote the complete active law pack for (H). It determines the positive admissible domain:

\[
\operatorname{Adm}_K(H).
\]

An operation not defined on this domain is not made lawful by adding a negative warning. It is simply unavailable there.

The law pack includes, as applicable:

- admitted assumptions;
- legal inference operations;
- comparison and transport requirements;
- equivalence relations;
- active invariants;
- boundary witnesses;
- recovery witnesses;
- and compile gates.

### Definition 1.3: The theorem target-role

The target role is:

\[
Y_H^{\Theta}
=
\text{construct and lawfully seat a theorem answering }H.
\]

This is a role, not an ontologically privileged object class. The objects primitive for this target may differ from the primitive objects required for another derivation.

### Definition 1.4: Theorem packet

A theorem packet is:

\[
\theta
=
(A_\theta,C_\theta,\Pi_\theta,B_\theta,\rho_\theta,\operatorname{Prov}_\theta),
\]

where:

- (A_\theta) is the typed assumption family;
- (C_\theta) is the claimed consequence;
- (\Pi_\theta) is the proof ledger;
- (B_\theta) is the boundary of the claim;
- (\rho_\theta) is carried unresolved residue;
- (\operatorname{Prov}_\theta) is the provenance and ancestry receipt.

A sentence lacking these recoverable relations may be a claim-face, conjecture, mnemonic, or pressure object. It is not yet a closed theorem packet.

### Definition 1.5: Proof ledger

A proof ledger is a finite or well-founded directed derivation graph:

\[
\Pi_\theta=(V_\theta,E_\theta,\prec_\theta).
\]

Its leaves are typed assumptions, definitions, admitted observations, or previously seated results. Its internal vertices are descendant claims. Its directed edges are applications of admitted inference operations. Its distinguished terminal vertex carries (C_\theta).

Well-foundedness means that no conclusion depends upon an ungrounded infinite regress inside the ledger. Equivalently, each proof vertex has an ordinal rank strictly greater than the ranks of the premises from which it is produced.

### Definition 1.6: Sound proof transition

An edge:

\[
(v_1,\ldots,v_m)
\xrightarrow{o}
w
\]

is sound on (\operatorname{Adm}_K(H)) when (o\) is admitted by (K) and:

\[
v_1\land\cdots\land v_m
\Longrightarrow
w
\]

holds throughout that domain.

This condition is indispensable. Recovery can reveal what a proof packet says and whether it closes under PIE; recovery alone cannot turn an unsound inference rule into a sound one.

### Definition 1.7: Proof descendants

The proof descendants of (\theta) are:

\[
\mathcal D_K(\theta)
=
\operatorname{Generate}_K(H,\theta,\Pi_\theta).
\]

They include every outcome-bearing object generated by lawful proof execution, including:

- used assumptions and definitions;
- intermediate consequences;
- inference receipts;
- admitted variations and law-break receipts;
- counterexamples and failed branches;
- separator witnesses;
- ancestry edges;
- boundary witnesses;
- deletion-stress receipts;
- present observations;
- lawful temporal-pullback receipts;
- and typed residue.

Only descendants that actually enter the admitted proof-state are evidence for internal theorem construction.

### Definition 1.8: Inferentially essential distinction

A distinction (e) in a theorem packet is inferentially essential when changing or deleting (e), while holding the admitted comparison conditions fixed, changes at least one of:

- the theorem's consequence on (\operatorname{Adm}_K(H));
- its admissible domain;
- its proof obligations;
- its real separators;
- its closure status;
- or its inferential equivalence class.

Write:

\[
e\in\operatorname{Ess}_K(\theta).
\]

Decorative prose and redundant proof steps need not be essential. Outcome-bearing distinctions are.

### Definition 1.9: Inferential equivalence

For theorem packets (\theta) and (\theta'), define:

\[
\theta\approx_{H,K}\theta'
\]

when no admitted proof obligation, consequence, countermodel, separator, intervention, boundary test, or compile result distinguishes them on (\operatorname{Adm}_K(H)).

The lawful theorem target is therefore an inferential class:

\[
[\theta]_{H,K}\in\Theta_H/{\approx_{H,K}},
\]

not a privileged wording, notation, proof order, or external implementation.

### Definition 1.10: Second-order proof sorting

The theorem sorting operation is the PIE second-order sort restricted to proof descendants:

\[
\operatorname{Sort}_2(\mathcal D_K(\theta))
=
(\mathcal E_\theta,\Delta_\theta,\mathcal A_\theta,\rho_\theta),
\]

where:

- (\mathcal E_\theta) contains same-operation classes;
- (\Delta_\theta) contains real distinctions and separators;
- (\mathcal A_\theta) contains proof ancestry;
- (\rho_\theta) contains surviving typed residue.

Sorting is lawful only if it does not erase a real distinction, forge an ancestry edge, or relabel residue as closure.

### Definition 1.11: Theorem recovery

The theorem recovery map is:

\[
\operatorname{Recover}^{\Theta}_K:
\operatorname{Sort}_2(\mathcal D_K(\theta))
\longrightarrow
\Theta_H/{\approx_{H,K}}
\sqcup
\mathcal F_H
\sqcup
\mathcal R_H,
\]

where the output is respectively:

- a recovered theorem-class;
- an unresolved candidate fiber;
- or lawful residue.

Faithful recovery of (\theta) means:

\[
\operatorname{Recover}^{\Theta}_K
\left(
\operatorname{Sort}_2(\mathcal D_K(\theta))
\right)
=
[\theta]_{H,K}.
\]

### Definition 1.12: Quotient-internal residue

Residue (\rho) is quotient-internal to ([\theta]_{H,K}) when varying it cannot change any admitted consequence, boundary, or compile result of the class:

\[
\operatorname{QInt}_K(\rho;[\theta])=1.
\]

Equivalently, no admitted witness separates two theorem packets solely by that residue:

\[
\nexists W\in K:
W(\theta)\neq W(\theta')
\quad
\text{for }\theta,\theta'\in[\theta]_{H,K}.
\]

Residue that changes the conclusion, its domain, or an active proof obligation is not quotient-internal.

### Definition 1.13: Theorem closure statuses

A theorem packet has exactly three honest closure modes:

1. `ACCEPTED`: faithful recovery returns ([\theta]), every active obligation passes, and (\rho=0).
2. `ACCEPTED_WITH_RESIDUE`: faithful recovery returns ([\theta]), every active obligation passes, and all remaining residue is explicitly carried and quotient-internal.
3. `REJECTED` or `OPEN_WITH_RESIDUE`: recovery fails, a real separator remains unresolved, an active obligation fails, provenance breaks, or residue can change the theorem's outcome.

Only the first two modes permit compilation, and the second seats the class rather than pretending to have selected a distinguished raw representative.

---

## 2. Candidate Formation Without a Truth Oracle

The theorem-builder does not begin with a class already labelled true.

### Definition 2.1: Law-break export

Let (L) be a proposed theorem face and let (\mathcal V_{H,K}) be its admitted variation family. A law-break audit seeks a transform (T\in\mathcal V_{H,K}) and a preserved criterion (I_L) such that:

\[
I_L(Tx)=I_L(x)
\quad\text{while}\quad
L(Tx)\neq L(x).
\]

When such a transform exists, (L) is not the governing invariant on that variation family. The audit exports the surviving invariant, the failed face, the transform receipt, and the exclusion boundary as descendants.

Law breaking does not prove the final theorem. It generates lawful pressure on the candidate category.

### Definition 2.2: The theorem local-cut family

For the target (Y_H^{\Theta}), define:

\[
\mathcal P_{H,K}^{\Theta}
=
\left{
\chi:
\begin{array}{l}
\operatorname{Suff}_{H,K}(\chi)=1,\\
\operatorname{Recov}_{H,K}(\chi,\mathcal D_H)=1,\\
\operatorname{TurtleStable}_{H,K}(\chi)=1,\\
\operatorname{Boundary}_{H,K}(\chi)=1,\\
\operatorname{Minimal}_{H,K}(\chi)=1
\end{array}
\right}
/{\approx_{H,K}}.
\]

Here:

- sufficiency means that (\chi) contains enough typed structure to begin the target derivation without importing owner-changing machinery;
- recoverability means that it regenerates the descendant family it claims to govern;
- turtle stability means that its preserved criterion survives admitted presentation changes;
- boundary means that it excludes at least one real alternative;
- minimality means that no strictly smaller cut retains sufficiency, recoverability, stability, and boundary simultaneously.

This is a target-indexed primitive family. It does not claim to be an absolute primitive of all reasoning.

### Definition 2.3: Lawful candidate category and canonical face

Let:

\[
\operatorname{Cat}^{\Theta}_K(H)
\subseteq
\Theta_H/{\approx_{H,K}}
\]

contain the theorem faces admitted by the local-cut, law-break, proof-domain, provenance, and boundary requirements.

If this category is empty, no theorem is presently constructible.

If it contains an unresolved non-equivalent fiber, that fiber must be separated or carried.

When the canonicalization rule is defined, let:

\[
[\theta_\star]
=
\mu\left(\operatorname{Cat}^{\Theta}_K(H)\right).
\]

The rule (\mu) selects a minimal lawful theorem face. It does not manufacture truth and may not erase a real tie. A non-quotient tie remains residue.

---

## 3. The PIE Theorem-Building Operator

Define the theorem-targeted phases:

\[
G^{\Theta}_{H,K}
=
\left.\operatorname{Generate}_K\right|_{\Theta_H},
\]

\[
S^{\Theta}_{H,K}
=
\left.\operatorname{Sort}_2\right|_{\mathcal D_K(\Theta_H)},
\]

\[
R^{\Theta}_{H,K}
=
\left.\operatorname{Recover}_K\right|_{S^{\Theta}_{H,K}},
\]

\[
C^{\Theta}_{H,K}
=
\left.\operatorname{Compile}_K\right|_{R^{\Theta}_{H,K}}.
\]

Then:

\[
\boxed{
\mathcal F^{\Theta}_{H,K}
=
C^{\Theta}_{H,K}
\circ
R^{\Theta}_{H,K}
\circ
S^{\Theta}_{H,K}
\circ
G^{\Theta}_{H,K}.
}
\]

This is not a claim that two visually similar diagrams are automatically isomorphic. It is a restriction of the already-seated operator-owned closure topology to a typed target domain.

Its output is:

\[
\mathcal F^{\Theta}_{H,K}(\theta)
\in
\left{
\operatorname{Seat}([\theta]),
\operatorname{Seat}([\theta],\rho_{\rm qint}),
\operatorname{Carry}(\rho),
\operatorname{Reject}
\right}.
\]

---

## 4. Preliminary Lemmas

### Lemma 4.1: Internal proof evidence has no non-descendant source

Every object available to an internal theorem-builder belongs to the generated proof-state or enters it through an admitted receipt.

#### Proof

The theorem-builder can use assumptions, observations, definitions, prior theorems, comparisons, transformations, and external communications only after those objects occur in its admitted proof-state.

Once admitted, each is either a proof descendant or an ancestry-linked input receipt. An object that never enters the proof-state cannot affect any internal proof operation.

Therefore:

\[
\operatorname{Evidence}_{H,K}(\theta)
\subseteq
\mathcal D_K(\theta)\cup\operatorname{Prov}_\theta.
\]

QEC.

### Lemma 4.2: Inferential trace necessity

For every inferentially essential distinction (e\in\operatorname{Ess}_K(\theta)) that is internally recoverable, at least one proof descendant must change when (e) is lawfully changed or deleted.

#### Proof

Assume (e) is inferentially essential and internally recoverable. Suppose, for contradiction, that (e) leaves no distinguishing proof descendant.

Then there exists an admitted alternative (e') such that replacing (e) by (e') changes the theorem's inferential class but leaves all available proof descendants unchanged:

\[
\mathcal D_K(\theta[e])
\equiv
\mathcal D_K(\theta[e']).
\]

By Lemma 4.1, the internal recovery process receives identical evidence in both cases. Therefore it returns the same recovered class:

\[
R^{\Theta}_{H,K}
\left(S^{\Theta}_{H,K}(\mathcal D_K(\theta[e]))\right)
=
R^{\Theta}_{H,K}
\left(S^{\Theta}_{H,K}(\mathcal D_K(\theta[e']))\right).
\]

But (e) is inferentially essential, so the two packets are not equivalent. Recovery therefore cannot be faithful on both.

This contradicts internal recoverability of the essential distinction.

Hence:

\[
\boxed{
e\in\operatorname{Ess}_K(\theta)
\land
\operatorname{Recoverable}_K(e)
\Longrightarrow
\exists d_e\in\mathcal D_K(\theta)
\text{ that separates }e\text{ from an admitted alternative.}
}
\]

QEC.

### Lemma 4.3: Sound well-founded ledger composition

If every leaf of (\Pi_\theta) is an admitted assumption or previously seated result, and every proof transition is sound on (\operatorname{Adm}_K(H)), then:

\[
A_\theta
\models_{\operatorname{Adm}_K(H)}
C_\theta.
\]

#### Proof

Assign each proof vertex its well-founded rank.

At rank zero, every vertex is an admitted assumption, definition, observation condition, or previously seated result. It therefore holds conditionally under the theorem's declared assumptions and domain.

Assume every vertex of rank below (\alpha) follows from (A_\theta). Let (w) have rank (\alpha). Its premises have lower rank, and the edge producing (w) is sound. Therefore (w) follows from (A_\theta).

By well-founded induction, every proof vertex follows from (A_\theta), including the distinguished terminal vertex (C_\theta).

QEC.

### Lemma 4.4: Non-erasing sorting preserves theorem-relevant disagreement

Assume (S^{\Theta}_{H,K}) preserves real distinctions, ancestry edges, and typed residue. Then two packets can enter the same sorted same-operation class only if every distinction erased by the quotient is inferentially inoperative on the admitted domain.

#### Proof

Suppose two packets differ by an inferentially operative distinction. By definition, some admitted consequence, boundary, separator, proof obligation, or compile result distinguishes them. That witness belongs to (\Delta_\theta) or produces typed residue.

The non-erasure condition forbids its deletion during sorting. Therefore the packets cannot collapse solely into one same-operation class.

QEC.

---

## 5. Main Theorem

### Theorem: Lawful Construction by Recoverable Proof Closure

Let (H) be a shaped theorem problem, let (K) be its admitted law pack, and let:

\[
[\theta_\star]
=
\mu\left(\operatorname{Cat}^{\Theta}_K(H)\right)
\]

be a defined canonical theorem-class rather than an unresolved non-equivalent fiber.

Assume:

1. **Positive admission:** every operation used by (\Pi_{\theta_\star}) is defined on (\operatorname{Adm}_K(H)).
2. **Well-founded ancestry:** (\Pi_{\theta_\star}) is finite or well-founded, and every used dependency is present in its ancestry ledger.
3. **Sound transition:** every proof transition is truth-preserving on the admitted domain.
4. **Sufficient proof export:** every inferentially essential distinction exports at least one recoverable proof descendant, and the relations needed to compose those descendants are preserved.
5. **Non-erasing sort:** (S^{\Theta}_{H,K}) preserves every real separator, ancestry edge, and outcome-changing residue.
6. **Faithful recovery:** the sorted descendant field recovers the candidate theorem-class:

   \[
   R^{\Theta}_{H,K}
   \left(
   S^{\Theta}_{H,K}
   \left(
   G^{\Theta}_{H,K}(\theta_\star)
   \right)
   \right)
   =
   [\theta_\star]_{H,K}.
   \]

7. **Boundary witness:** (B_{\theta_\star}) states the domain on which the proof operations, assumptions, and recovery claim are valid, and no local hinge is promoted into a larger claim without a separate boundary witness.
8. **Honest residue:** every unresolved remainder is either eliminated by a lawful separator or carried as typed residue; no outcome-changing residue is treated as quotient-internal.
9. **Compile gate:** compilation occurs only when the generated and recovered theorem-classes agree and all active proof obligations pass.

Then all of the following hold.

#### A. Semantic theorem consequence

\[
\boxed{
A_{\theta_\star}
\models_{\operatorname{Adm}_K(H)}
C_{\theta_\star}.
}
\]

#### B. Recoverable theorem ownership

The proof descendants recover the theorem packet up to inferential equivalence:

\[
\boxed{
\operatorname{Recover}^{\Theta}_K
\left(
\operatorname{Sort}_2(\mathcal D_K(\theta_\star))
\right)
=
[\theta_\star]_{H,K}.
}
\]

#### C. Honest closure trichotomy

Exactly one of the following applies:

\[
\rho_{\theta_\star}=0
\Longrightarrow
\operatorname{ACCEPTED},
\]

\[
\rho_{\theta_\star}\neq0
\land
\operatorname{QInt}_K(\rho_{\theta_\star};[\theta_\star])=1
\Longrightarrow
\operatorname{ACCEPTED\_WITH\_RESIDUE},
\]

or:

\[
\operatorname{QInt}_K(\rho_{\theta_\star};[\theta_\star])=0
\Longrightarrow
\operatorname{OPEN\_WITH\_RESIDUE}
\text{ or }
\operatorname{REJECTED}.
\]

Only the first two cases permit theorem compilation.

#### D. Necessity of sufficient proof recovery

For every theorem constructed internally under this closure discipline:

\[
\boxed{
\operatorname{LawfulTheoremSeat}_K([\theta])
\Longrightarrow
\operatorname{SufficientProofRecovery}_K(\mathcal D_K(\theta)).
}
\]

#### E. No boundary overpromotion

The compiled theorem asserts only:

\[
A_{\theta_\star}
\Longrightarrow
C_{\theta_\star}
\quad
\text{on }\operatorname{Adm}_K(H)\cap B_{\theta_\star}.
\]

It does not thereby assert the same consequence outside that domain.

### Proof

By assumption 2, the proof ledger is well-founded. By assumptions 1 and 3, each ledger transition is admitted and sound. Lemma 4.3 therefore gives:

\[
A_{\theta_\star}
\models_{\operatorname{Adm}_K(H)}
C_{\theta_\star}.
\]

This establishes semantic consequence before compilation. Compile does not create that consequence; it seats the result of its lawful derivation.

By assumption 4 and Lemma 4.2, every inferentially essential distinction has a descendant separator. By assumption 5 and Lemma 4.4, sorting cannot erase those separators, ancestry edges, or outcome-changing residues. Therefore the sorted field retains every distinction required to distinguish ([\theta_\star]) from a nonequivalent candidate.

Assumption 6 now gives faithful theorem recovery. The proof field does not merely end with text matching (C_{\theta_\star}); its complete descendant structure recovers the inferential owner-class that generated it.

Assumption 7 prevents the local success of the proof route from self-promoting into a larger domain. The boundary is part of the theorem packet and therefore part of what recovery must reproduce.

Assumption 8 divides remaining uncertainty honestly. If residue is zero, exact closure is available. If residue is nonzero but quotient-internal, the theorem-class closes while the choice of raw representative remains unresolved. If residue changes any admitted consequence or boundary, it is a real separator and closure remains open or rejected.

By assumption 9, compilation occurs only in the first two cases. Thus the compiled object is exactly the sound, recovered, boundary-limited theorem-class established above.

It remains to prove the necessity direction.

Suppose an internally built theorem is lawfully seated while sufficient proof recovery fails. Then at least one of the following occurs:

1. an inferentially essential distinction leaves no descendant trace;
2. a trace exists but is inaccessible to the recovery route;
3. the trace is accessible but cannot be classified or compared;
4. local recovered proof classes cannot be composed;
5. an ancestry edge is missing;
6. an outcome-changing residue is erased;
7. the recovered class differs from the generated class.

In case 1, Lemma 4.2 shows that the theorem cannot be distinguished from a nonequivalent alternative. In cases 2 and 3, the distinction is present but not internally recoverable. In case 4, the terminal claim does not follow as a composed proof object. In case 5, sound ancestry cannot be reconstructed. In case 6, non-erasure fails. In case 7, the round trip fails.

Every case blocks lawful closure. This contradicts the supposition that the theorem was lawfully seated.

Therefore lawful internal theorem construction requires sufficient recoverable proof descendants, sound composition, boundary preservation, and honest residue handling.

\[
\boxed{
\operatorname{LawfulTheoremSeat}_K([\theta])
\Rightarrow
\operatorname{SufficientProofRecovery}_K(\mathcal D_K(\theta)).
}
\]

QEC.

---

## 6. Deletion-Stress Corollary

Let (x) be any component of the theorem packet or proof ledger. Apply deletion stress.

If deleting (x) changes the next legal proof operation, recovered class, boundary, or closure result, then deletion must produce typed residue:

\[
\operatorname{del}(x)
\Longrightarrow
\rho_x.
\]

If deleting (x) changes none of those objects, then (x) was not inferentially essential relative to (H), (K), and the admitted equivalence relation.

Thus a minimal QEC theorem packet is not the shortest prose object. It is the packet from which no outcome-bearing component can be deleted without producing a visible recovery or closure change.

QEC.

---

## 7. Temporal-Pullback Extension

Let (O_\theta) be a family of deferred proof obligations. For (o\in O_\theta), suppose a later explicit execution (P_+(o)) exists and an earlier unresolved presentation (P_-(o)) is proposed through:

\[
P_-(o)
=
\Phi_{\tau_o}^{-1}
P_+(o)
\Phi_{\tau_o}.
\]

The pullback is admissible only if:

1. the earlier and later objects share the same lawful family decomposition;
2. the fixed bridge is preserved;
3. the keep rule is unchanged;
4. no candidate-specific retuning is introduced;
5. the historical state needed for the comparison is preserved;
6. causal order is not reversed;
7. every unresolved downstream bridge remains residue upstream.

Define:

\[
\mathcal D_{\rm tpull}(\theta)
=
\bigcup_{o\in O_\theta}
\operatorname{Export}(P_-(o)),
\]

and:

\[
\mathcal D_K^{\rm total}(\theta)
=
\mathcal D_K^{\rm present}(\theta)
\cup
\mathcal D_{\rm tpull}(\theta).
\]

### Corollary

Replacing (\mathcal D_K^{\rm present}(\theta)) by (\mathcal D_K^{\rm total}(\theta)) in the main theorem is lawful when all pullback conditions above hold.

The pulled-back object changes the readability and ancestry of the proof packet. It does not make an unsound inference sound, reverse the causal order of discovery, or promote an unresolved bridge into closure.

Temporal pullback is therefore an admissible evidence-extension mechanism inside theorem-building. It is not the proof that theorem-building exists.

QEC.

---

## 8. Progressive Theorem Recovery

Some theorem problems do not export a finite separating ledger immediately.

Let:

\[
Q_\Theta
=
\Theta_H/{\approx_{H,K}}
\]

be a compact candidate class-space. Let each admissible proof receipt define a continuous trace component:

\[
\tau_i:Q_\Theta\to Y_i,
\]

where every (Y_i) is Hausdorff. Let the complete trace map:

\[
\tau=(\tau_1,\tau_2,\ldots)
\]

separate inferential classes.

For the operative theorem-class ([\theta_\star]), define the surviving candidate set after (n) receipts:

\[
K_n
=
\left{
q\in Q_\Theta:
\tau_i(q)=\tau_i([\theta_\star])
\text{ for every }i\le n
\right}.
\]

Then:

\[
K_1\supseteq K_2\supseteq\cdots
\]

and:

\[
\boxed{
\bigcap_{n\ge1}K_n
=
\{[\theta_\star]\}.
}
\]

Moreover, for every neighborhood (U) of ([\theta_\star]), there exists a finite (N) such that:

\[
K_N\subseteq U.
\]

### Proof

Every (K_n) contains ([\theta_\star]), and each added receipt preserves all earlier constraints, so the sequence is nested.

Because singleton sets in each Hausdorff (Y_i) are closed and each (\tau_i) is continuous, every (K_n) is closed. Compactness of (Q_\Theta) therefore makes each (K_n) compact.

If (q\) survives every finite stage, then it agrees with ([\theta_\star]) on every trace component. Complete trace separation gives:

\[
q=[\theta_\star].
\]

Hence the intersection is the singleton theorem-class.

Now let (U) be a neighborhood of ([\theta_\star]). Suppose no finite (K_N) lies inside (U). Then:

\[
F_n=K_n\cap(Q_\Theta\setminus U)
\]

is a nonempty nested sequence of compact sets. Compactness gives a point in every (F_n), hence a point outside (U) that survives every trace. This contradicts the singleton intersection.

Therefore some finite (K_N\subseteq U).

QEC.

### Finite-exact boundary

Progressive convergence does not imply that some finite stage satisfies:

\[
K_N=\{[\theta_\star]\}.
\]

Finite exact recovery requires an additional isolation condition, such as ([\theta_\star]) being isolated in (Q_\Theta), or the operative candidate space being finite.

Until such a condition is earned, the lawful output is progressive contraction with carried residue, not invented finite certainty.

---

## 9. Minimal QEC Theorem Ledger

A reproducible theorem object should preserve at least:

\[
\Pi^{\rm QEC}_\theta
=
\left(
\begin{array}{l}
H, K, \operatorname{Adm}_K(H),
A_\theta,C_\theta,
\mathcal V_\theta,I_\theta,
\Pi_\theta,\operatorname{Prov}_\theta,\\
\mathcal D_K^{\rm present},
\mathcal D_{\rm tpull},
\operatorname{Sort}_2(\mathcal D),
[\theta]_{H,K},
B_\theta,\rho_\theta,
\operatorname{ClosureReceipt},
K\to K'
\end{array}
\right).
\]

This packet records:

- what problem shaped the theorem role;
- what assumptions and operations were admitted;
- what candidate face was broken;
- what invariant survived;
- what descendants were generated;
- what later execution was lawfully pulled back;
- what was treated as equivalent;
- what remained a real separator;
- how proof ancestry was preserved;
- what theorem-class was recovered;
- what boundary limited the claim;
- what residue remained;
- and whether compilation changed the seated state.

The requirement is not to preserve every intuition. It is to preserve every outcome-bearing proof-state transition.

---

## 10. Construction Route

The explicit QEC theorem-building route is:

\[
\boxed{
\begin{aligned}
&\text{type the theorem target }Y_H^{\Theta}\\
&\to\text{ admit }K\text{ and }\operatorname{Adm}_K(H)\\
&\to\text{break candidate faces under lawful variation}\\
&\to\text{export invariants, failures, boundaries, and receipts}\\
&\to\text{form the target-indexed local-cut family}\\
&\to\text{select a minimal lawful theorem face with }\mu\\
&\to\text{execute the proof ledger}\\
&\to\text{sort same-operation classes without erasing separators}\\
&\to\text{recover the inferential owner-class}\\
&\to\text{close exactly, close with quotient residue, or carry/reject}\\
&\to\text{compile only the lawfully recovered class.}
\end{aligned}
}
\]

The route may recur whenever a separator generates new proof descendants. Recurrence is not failure. It is the lawful response to an unresolved candidate fiber.

---

## 11. What This Theorem Does Not Prove

It does not prove:

- that every shaped problem has a theorem;
- that every true theorem is discoverable by the current operator inventory;
- that theorem discovery is decidable;
- that every proof terminates finitely;
- that compact progressive recovery implies finite exact identification;
- that one wording or proof implementation is uniquely correct;
- that successful recovery compensates for unsound inference rules;
- that a local proof automatically applies outside its boundary;
- that observational equivalence is raw identity;
- that an unresolved separator may be renamed away;
- that temporal pullback reverses causation or creates proof validity;
- or that compilation proves an ontology beyond the theorem's admitted domain.

The theorem establishes a conditional construction and a necessary recovery law for internally built theorem packets.

---

## 12. Final Compression

The necessity law is:

\[
\boxed{
\operatorname{LawfulTheoremSeat}_K([\theta])
\Longrightarrow
\operatorname{SufficientProofRecovery}_K(\mathcal D_K(\theta)).
}
\]

The conditional construction law is:

\[
\boxed{
\begin{array}{c}
\text{sound proof generation}
+
\text{non-erasing sort}
+
\text{faithful recovery}\\
+
\text{boundary witness}
+
\text{honest residue closure}
\end{array}
\Longrightarrow
\operatorname{Compile}([\theta]).
}
\]

The operator identity is:

\[
\boxed{
\operatorname{TheoremBuild}_{H,K}
=
\left.
\operatorname{RuntimeClosure}_K
\right|_{Y_H^{\Theta}}.
}
\]

The practical read is:

> Generate the proof consequences. Preserve their real distinctions and ancestry. Recover the claim that owns them. Carry every unresolved remainder. Seat only the class that survives the round trip within its stated boundary.

A theorem is therefore not merely a sentence followed by persuasive prose.

It is a boundary-limited inferential owner-class that can be faithfully recovered from the lawful descendants of its own proof.

Quite evidently cabbage.

QEC.
