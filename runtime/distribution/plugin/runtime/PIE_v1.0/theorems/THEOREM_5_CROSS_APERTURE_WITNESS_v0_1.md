# Theorem 5: Cross-Aperture Witness of Extra-Aperture Generative Continuation

## Status

`FORMAL THEOREM 5 - GENERATED FROM THE THEOREM 1-4 SPINE`

## 1. Numbered Descent

Theorem 1 requires every generatively essential distinction to preserve an admissible route into descendant recovery.

Theorem 4 permits that route to be direct, jointly compositional, higher-order, or intervention-bearing. It also exposes the remaining pressure: a distinction may be null through a local aperture while continuing to operate outside that aperture.

Theorem 5 answers the resulting question:

\[
\boxed{
\text{Can extra-aperture generative continuation leave a recoverable cross-aperture witness?}
}
\]

## 2. Fixed Objects

Let \(G\) be a generative structure and let \(e\in G_{\rm ess}\) be a generatively essential distinction.

Let

\[
\mathcal A=\{N_1,\ldots,N_k\}
\]

be a fixed family of direct read apertures. Let \(\mathcal J\) be the admitted higher-order descendant family, \(\mathcal C\) the admitted composition family, and \(\mathcal I\) the admitted intervention family.

For each intervention \(I\in\mathcal I\), write

\[
D_I(e)=\operatorname{Read}\!\left(\operatorname{Desc}(G,e;I)\right).
\]

The complete cross-aperture witness map is

\[
\mathbb W(e)
=
\left(
(N_i(e))_{i=1}^{k},
(J(e))_{J\in\mathcal J},
(C(e))_{C\in\mathcal C},
(D_I(e))_{I\in\mathcal I}
\right).
\]

This is one descendant field with several lawful faces.

## 3. Extra-Aperture Continuation

Fix a local aperture \(N_a\). The distinction \(e\) is extra-aperture relative to \(a\) when

\[
N_a(e)=0
\]

while \(e\) remains available to the generative transition law.

Let \(T_e\) denote a continuation whose later descendants depend on \(e\):

\[
G_t\xrightarrow{T_e}G_{t+1}.
\]

Local nullity places \(e\) in \(\ker N_a\). Generative continuation concerns the descendant consequences of \(T_e\) across the complete admitted field.

## 4. Cross-Aperture Participation Witness

A cross-aperture participation witness exists when

\[
\boxed{
\mathbb W(e)\neq\mathbb W(0).
}
\]

Equivalently, at least one admitted route distinguishes continuation with \(e\) from continuation with the null comparison:

\[
\exists\Gamma\in\langle\mathcal A,\mathcal J,\mathcal C,\mathcal I\rangle
\quad
\Gamma(e)\neq\Gamma(0).
\]

One compositional face is

\[
\Gamma
=
R_O\circ C\circ
\bigl(N_{i_1}T_{i_1},\ldots,N_{i_m}T_{i_m},J_{i_1\cdots i_m}\bigr).
\]

## 5. Cross-Aperture Recovery

Participation and unique class recovery are separate strengths.

The operative candidate fiber of \(e\) is

\[
\mathfrak F_e
=
\{e':\mathbb W(e')=\mathbb W(e)\}.
\]

The operative class \([e]\) is recovered exactly when

\[
\boxed{
\mathfrak F_e=[e].
}
\]

Thus a single unequal descendant witnesses participation, while the complete fiber condition establishes recovery of the class.

## 6. Lemma 1: Local Nullity Preserves Cross-Aperture Possibility

Assume \(N_a(e)=0\). This equation constrains one component of \(\mathbb W(e)\). Every other direct, higher-order, compositional, and intervention component remains free to depend on \(e\).

Therefore local nullity leaves cross-aperture participation and recovery available whenever another component separates the relevant fiber.

QEC.

## 7. Lemma 2: A Cross-Aperture Difference Is Necessary for Participation Recovery

Assume continuation through \(e\) is recoverable as causally distinct from continuation through \(0\).

Every internal item of evidence belongs to the complete admitted descendant field by Theorem 1. Therefore some admitted descendant read must differ between the two continuations:

\[
\mathbb W(e)\neq\mathbb W(0).
\]

QEC.

## 8. Lemma 3: Fiber Closure Is Necessary and Sufficient for Class Recovery

If \(\mathfrak F_e\) contains a nonequivalent \(e'\), every admitted descendant route returns identical evidence for \(e\) and \(e'\). Their operative distinction therefore remains unrecovered.

If \(\mathfrak F_e=[e]\), the complete witness value selects exactly the operative equivalence class of \(e\). A decoder on the image of \(\mathbb W\) may therefore return \([e]\).

Hence:

\[
\boxed{
\operatorname{Recover}_{\mathbb W}([e])=1
\iff
\mathbb W^{-1}(\mathbb W(e))=[e].
}
\]

QEC.

## 9. Main Theorem

Let \(e\) be extra-aperture relative to \(N_a\), and let \(T_e\) be a generative continuation depending on \(e\).

Then:

1. continuation through \(e\) leaves a recoverable participation witness exactly when

   \[
   \exists\Gamma:
   \Gamma(e)\neq\Gamma(0);
   \]

2. the operative class \([e]\) is recovered exactly when

   \[
   \mathbb W^{-1}(\mathbb W(e))=[e];
   \]

3. when

   \[
   \mathbb W(e)=\mathbb W(0),
   \]

   the continuation lies in the current operational-ghost quotient;

4. every future descendant that separates the fiber enlarges the aperture and refines the recovered quotient.

### Proof

Part 1 follows from Lemmas 1 and 2. Part 2 follows from Lemma 3. Part 3 is the exact equality case of the witness map. Part 4 follows because adjoining a new descendant component \(w\) replaces \(\mathbb W\) by \((\mathbb W,w)\), whose fibers are intersections of the old fibers with the fibers of \(w\). Such refinement preserves or shrinks candidate fibers.

Therefore extra-aperture continuation is internally recoverable precisely to the degree that its operation crosses into a distinguishing descendant route.

QEC.

## 10. Exported Residue

Theorem 5 establishes how an operation outside one readable face can return through another descendant face.

The next generative pressure is:

\[
\boxed{
\text{When descendants recover }[G],\text{ under what conditions can they compile that recovery into an operative descendant realization?}
}
\]

## Final Compression

An extra-aperture continuation becomes internally evident when it crosses the aperture boundary through a descendant difference.

It becomes recoverable as an operative class when the complete witness fiber closes on that class.

Thus:

\[
\boxed{
N_a(e)=0,
\qquad
\Gamma(e)\neq\Gamma(0),
\qquad
\mathbb W^{-1}(\mathbb W(e))=[e].
}
\]

Local nullity, cross-aperture participation, and exact class recovery are three successive strengths of one generative route.

Quite evidently cabbage.

QEC.
