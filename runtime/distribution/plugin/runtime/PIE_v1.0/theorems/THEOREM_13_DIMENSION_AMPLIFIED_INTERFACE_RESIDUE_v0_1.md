# Theorem 13: Dimension-Amplified Interface Residue and the Discrete Aperture Crossover

## Status

> FORMAL CONDITIONAL THEOREM 13 — PROVED

> PERIODIC-LATTICE APPLICATION — PROVED UNDER THE DECLARED CARRIER

> SPACETIME-CONE APPLICATION — OPEN

Date: 2026-08-18

Quite evidently cabbage.

---

## 0. Epoch Boundary

The theorem number and the current operational epoch number are both 13.

That coincidence is not used as evidence.

Epoch 13 — Resident PIE supplies the current pre-reply operational frame:

\[
\mathcal C_t=(I,E,V,F,D,X,S,P,K),
\]

with the route:

\[
\text{invariants}
\to
\text{generic engine}
\to
\text{variation}
\to
\text{field equation}
\to
\text{dynamics}
\to
\text{expand}
\to
\text{select}
\to
\text{project}
\to
\text{close}.
\]

Theorem 13 is seated in the main theorem spine because its proof is self-sufficient.

Epoch 13 remains the operational owner of the live aperture cycle.

The theorem does not derive its truth from the epoch label.

---

## 1. Numbered Descent

Theorem 12 established:

\[
\boxed{
\text{resolution must be increased before the quotient that erased the distinction.}
}
\]

In particular, a scalar rank or count cannot recover shape-dependent interface information once shape has been discarded.

The current PIE interface registry carries two descendants:

\[
\frac{|\partial S_{\rm parity}|}{|\partial S_{\rm slab}|}
=
\frac{nL}{2},
\]

and:

\[
\mu(n,R)
=
\frac{2n}{2R+1}.
\]

Those descendants were previously carried with session-source provenance.

Theorem 13 supplies their exact mathematical parent:

1. the periodic lattice carrier;
2. the cut projector;
3. the PIE interface operator;
4. the interface edge measure;
5. the rank quotient;
6. the local aperture window.

The forced object is:

\[
\boxed{
\text{same rank}
\not\Rightarrow
\text{same interface},
}
\]

and the discrepancy between equal-rank shapes is amplified by dimension.

---

## 2. Periodic-Lattice Carrier

Fix integers:

\[
n\ge1,
\qquad
L\ge4,
\]

with \(L\) even.

Define the \(n\)-dimensional periodic lattice:

\[
\mathbb T_{n,L}
=
(\mathbb Z/L\mathbb Z)^n.
\]

Its vertex set is:

\[
V_{n,L}
=
\{0,1,\ldots,L-1\}^n.
\]

Two vertices \(x,y\) are adjacent when:

\[
y=x\pm e_j\pmod L
\]

for exactly one coordinate direction:

\[
j\in\{1,\ldots,n\}.
\]

The interaction radius is fixed at one lattice edge.

Let:

\[
A=A_{n,L}
\]

be the unweighted symmetric adjacency matrix of this graph.

Because \(L\ge4\), the \(+e_j\) and \(-e_j\) neighbors are distinct.

Every vertex therefore has degree:

\[
\deg(x)=2n.
\]

The carrier size is:

\[
\boxed{
N=|V_{n,L}|=L^n.
}
\]

The total number of undirected edges is:

\[
\boxed{
|E_{n,L}|=nL^n=nN.
}
\]

### Proof

There are \(N\) vertices, each incident to \(2n\) edges.

The degree sum counts every undirected edge twice:

\[
2|E_{n,L}|=2nN.
\]

Therefore:

\[
|E_{n,L}|=nN.
\]

QEC.

---

## 3. Cut Projector and Rank

Let:

\[
S\subseteq V_{n,L}.
\]

Define the diagonal cut projector:

\[
\Pi_S(x,x)
=
\begin{cases}
1,&x\in S,\\
0,&x\notin S.
\end{cases}
\]

Let:

\[
Q_S=I-\Pi_S.
\]

The projector rank is:

\[
\boxed{
r(S)=\operatorname{rank}\Pi_S=|S|.
}
\]

Define the undirected edge boundary:

\[
\partial S
=
\left\{
\{x,y\}\in E_{n,L}
:
x\in S,\ y\notin S
\right\}.
\]

Its interface size is:

\[
\boxed{
\iota(S)=|\partial S|.
}
\]

---

## 4. PIE Interface Operator on the Lattice

PIE defines the interface term:

\[
I_X
=
\Pi XQ
+
QX\Pi.
\]

For the adjacency carrier and cut projector, define:

\[
\boxed{
I_A(S)
=
\Pi_SAQ_S
+
Q_SA\Pi_S.
}
\]

This is the oriented adjacency across the cut.

The first half maps:

\[
Q_SV\rightarrow\Pi_SV,
\]

and the second maps:

\[
\Pi_SV\rightarrow Q_SV.
\]

---

## 5. Lemma 1: Double-Commutator Identity

For every projector \(\Pi\), complement \(Q=I-\Pi\), and carrier \(X\):

\[
\boxed{
[\Pi,[\Pi,X]]
=
\Pi XQ+QX\Pi.
}
\]

### Proof

Expand:

\[
[\Pi,X]
=
\Pi X-X\Pi.
\]

Then:

\[
\begin{aligned}
[\Pi,[\Pi,X]]
&=
\Pi(\Pi X-X\Pi)
-
(\Pi X-X\Pi)\Pi\\
&=
\Pi X
-
2\Pi X\Pi
+
X\Pi.
\end{aligned}
\]

Also:

\[
\begin{aligned}
\Pi XQ+QX\Pi
&=
\Pi X(I-\Pi)
+
(I-\Pi)X\Pi\\
&=
\Pi X
-
2\Pi X\Pi
+
X\Pi.
\end{aligned}
\]

Therefore:

\[
[\Pi,[\Pi,X]]
=
\Pi XQ+QX\Pi.
\]

QEC.

### Consequence

The interface registry's object:

\[
I_X=[\Pi,[\Pi,X]]
\]

is identical to the seated PIE interface block.

It is not a new primitive.

---

## 6. Lemma 2: The Operator Interface Exactly Counts Cut Edges

For the unweighted undirected adjacency carrier:

\[
\boxed{
\iota(S)
=
\frac12\lVert I_A(S)\rVert_F^2.
}
\]

Equivalently:

\[
\boxed{
\lVert I_A(S)\rVert_0
=
2\iota(S),
}
\]

where \(\lVert\cdot\rVert_0\) counts nonzero matrix entries.

### Proof

An undirected edge \(\{x,y\}\) crosses the cut exactly when one endpoint lies in \(S\) and the other lies in \(S^c\).

For each crossing edge:

\[
I_A(S)_{xy}=1
\]

and:

\[
I_A(S)_{yx}=1.
\]

No non-crossing adjacency survives either cross block.

Thus every undirected boundary edge contributes exactly two nonzero unit entries.

Therefore:

\[
\lVert I_A(S)\rVert_0=2|\partial S|.
\]

Since every surviving entry equals one:

\[
\lVert I_A(S)\rVert_F^2
=
\lVert I_A(S)\rVert_0
=
2|\partial S|.
\]

Hence:

\[
\iota(S)
=
\frac12\lVert I_A(S)\rVert_F^2.
\]

QEC.

### Meaning

On this carrier, graph cut size is not merely analogous to PIE interface.

It is an exact scalar read of the PIE interface operator.

---

## 7. Lemma 3: Rank-Conditioned Interface Bound

For every cut \(S\) of rank:

\[
r=|S|,
\]

the interface satisfies:

\[
\boxed{
\iota(S)
\le
2n\min(r,N-r).
}
\]

Consequently:

\[
\boxed{
\iota(S)
\le
nN.
}
\]

### Proof

Every boundary edge is incident to exactly one vertex on the smaller side of the cut.

Each vertex has degree \(2n\).

Therefore:

\[
\iota(S)
\le
2n\min(|S|,|S^c|)
=
2n\min(r,N-r).
\]

Since:

\[
\min(r,N-r)\le\frac N2,
\]

it follows that:

\[
\iota(S)\le nN.
\]

QEC.

---

## 8. Checkerboard Cut

Because \(L\) is even, define lattice parity:

\[
p(x)
=
\sum_{j=1}^n x_j
\pmod2.
\]

Let:

\[
S_{\rm parity}
=
\{x\in V_{n,L}:p(x)=0\}.
\]

Every nearest-neighbor step changes parity.

Therefore every lattice edge crosses:

\[
\partial S_{\rm parity}=E_{n,L}.
\]

The two parity classes have equal size:

\[
\boxed{
|S_{\rm parity}|
=
\frac N2.
}
\]

Its interface is:

\[
\boxed{
\iota(S_{\rm parity})
=
nN
=
nL^n.
}
\]

---

## 9. Theorem 13A: The Global Interface Maximum Occurs at Half Rank

For the even periodic lattice:

\[
\boxed{
\max_{S\subseteq V_{n,L}}\iota(S)
=
nN.
}
\]

This maximum is attained by the parity cut at:

\[
\boxed{
r=\frac N2.
}
\]

### Proof

Lemma 3 gives:

\[
\iota(S)\le nN
\]

for every cut.

The parity cut has rank \(N/2\) and crosses every edge:

\[
\iota(S_{\rm parity})
=
|E_{n,L}|
=
nN.
\]

Therefore the upper bound is attained at half rank and is the global maximum.

QEC.

### Boundary

The theorem says that a global maximizer exists at half rank.

It does not say:

- every half-rank cut is maximal;
- the parity cut is the only maximizer;
- random search will find the maximizer;
- the same formula holds on an odd torus;
- rank determines interface away from the maximizer.

---

## 10. Half-Slab Cut

Define the contiguous half slab:

\[
S_{\rm slab}
=
\left\{
x\in V_{n,L}
:
0\le x_1<\frac L2
\right\}.
\]

It has rank:

\[
\boxed{
|S_{\rm slab}|
=
\frac L2L^{n-1}
=
\frac N2.
}
\]

Only edges crossing the two slab faces contribute to its boundary.

Each face contains:

\[
L^{n-1}
\]

crossing edges.

Therefore:

\[
\boxed{
\iota(S_{\rm slab})
=
2L^{n-1}.
}
\]

QEC.

---

## 11. Theorem 13B: Exact Shape-Leverage Law

The parity cut and half slab have equal rank:

\[
r(S_{\rm parity})
=
r(S_{\rm slab})
=
\frac N2.
\]

Their interface ratio is:

\[
\boxed{
\Lambda_{\rm shape}(n,L)
:=
\frac{\iota(S_{\rm parity})}
{\iota(S_{\rm slab})}
=
\frac{nL}{2}.
}
\]

### Proof

Substitute the exact boundary counts:

\[
\begin{aligned}
\Lambda_{\rm shape}(n,L)
&=
\frac{nL^n}{2L^{n-1}}\\
&=
\frac{nL}{2}.
\end{aligned}
\]

QEC.

### Fixed-\(L\) Read

For fixed side length:

\[
\Lambda_{\rm shape}(n,L)
\propto n.
\]

Dimension linearly amplifies the interface difference between these two equal-rank shapes.

For \(L=4\):

\[
\boxed{
\Lambda_{\rm shape}(n,4)=2n.
}
\]

### Fixed-\(n\) Read

For fixed dimension:

\[
\Lambda_{\rm shape}(n,L)
\propto L.
\]

World extent also amplifies the contrast.

### Mixed-Sweep Warning

If both \(n\) and \(L\) change:

\[
\Lambda_{\rm shape}=\frac{nL}{2}
\]

mixes both axes.

Such a table cannot be interpreted as a dimension-only trend without controlling \(L\).

---

## 12. Corollary: Rank Is a Lossy Quotient of Interface Geometry

Let:

\[
q_{\rm rank}(S)=|S|.
\]

Then:

\[
q_{\rm rank}(S_{\rm parity})
=
q_{\rm rank}(S_{\rm slab})
=
\frac N2,
\]

while:

\[
\iota(S_{\rm parity})
\neq
\iota(S_{\rm slab})
\]

whenever:

\[
nL\neq2.
\]

Under the declared domain \(n\ge1\), \(L\ge4\), this inequality always holds.

Therefore no function:

\[
f:\{0,\ldots,N\}\rightarrow\mathbb R
\]

can recover the interface of every cut from rank alone:

\[
\boxed{
\iota
\neq
f\circ q_{\rm rank}.
}
\]

### Proof

If such \(f\) existed, equal rank would force equal interface:

\[
\iota(S_{\rm parity})
=
f(N/2)
=
\iota(S_{\rm slab}).
\]

But Theorem 13B gives:

\[
\frac{\iota(S_{\rm parity})}
{\iota(S_{\rm slab})}
=
\frac{nL}{2}
>1.
\]

Contradiction.

QEC.

### Shape Residue

Define the interface residue between two equal-rank shapes:

\[
\rho_{\rm shape}(S,T)
=
\iota(S)-\iota(T),
\qquad
|S|=|T|.
\]

For parity and slab:

\[
\boxed{
\rho_{\rm shape}
=
nL^n-2L^{n-1}
=
L^{n-1}(nL-2).
}
\]

This residue is erased by the rank quotient but remains recoverable from the interface operator.

That is an exact instance of Theorem 12.

---

## 13. Local Aperture Window

The interaction radius remains fixed at one lattice edge.

Introduce a separate aperture-window radius:

\[
R\in\mathbb Z_{\ge0}.
\]

These two radii must not be conflated.

Let:

\[
s=2R+1.
\]

Assume:

\[
\boxed{
s<L.
}
\]

This prevents the aperture window from wrapping completely around the torus.

For center \(a\in V_{n,L}\), define the axis-aligned \(\ell_\infty\) window:

\[
C_R(a)
=
\left\{
x\in V_{n,L}
:
d_\infty(x,a)\le R
\right\}.
\]

Under the no-wrap condition, \(C_R(a)\) is an \(n\)-dimensional lattice cube with side \(s\).

Its resolution is defined as its number of retained sites:

\[
\boxed{
\operatorname{Res}(C_R)
=
|C_R|
=
s^n.
}
\]

Its coupling interface is its crossing-edge count:

\[
\boxed{
\operatorname{Int}(C_R)
=
\iota(C_R).
}
\]

---

## 14. Lemma 4: Exact Local-Window Interface

For \(s=2R+1<L\):

\[
\boxed{
\operatorname{Int}(C_R)
=
2ns^{n-1}.
}
\]

### Proof

The cube has two boundary faces orthogonal to each of the \(n\) coordinate directions.

Each face contains:

\[
s^{n-1}
\]

outward crossing edges in its normal direction.

There are \(2n\) such directed geometric faces, and every crossing edge belongs to exactly one face-direction pair.

Therefore:

\[
\operatorname{Int}(C_R)
=
2ns^{n-1}.
\]

QEC.

---

## 15. Theorem 13C: Exact Interface-to-Resolution Law

Define:

\[
\mu(n,R)
:=
\frac{\operatorname{Int}(C_R)}
{\operatorname{Res}(C_R)}.
\]

Then:

\[
\boxed{
\mu(n,R)
=
\frac{2n}{2R+1}.
}
\]

### Proof

Using:

\[
\operatorname{Int}(C_R)
=
2n(2R+1)^{n-1}
\]

and:

\[
\operatorname{Res}(C_R)
=
(2R+1)^n,
\]

we obtain:

\[
\begin{aligned}
\mu(n,R)
&=
\frac{2n(2R+1)^{n-1}}
{(2R+1)^n}\\
&=
\frac{2n}{2R+1}.
\end{aligned}
\]

QEC.

### Conditional Scale Freedom

The value contains no \(L\):

\[
\mu(n,R)
=
\frac{2n}{2R+1}.
\]

It is therefore independent of world side length while:

\[
2R+1<L.
\]

This is conditional scale freedom.

It is not global independence from \(L\).

When:

\[
2R+1=L,
\]

the window is the entire torus and its external boundary is zero:

\[
\operatorname{Int}(C_R)=0.
\]

The no-wrap formula no longer applies.

---

## 16. Theorem 13D: The Crossover Lies Between Lattice Stages

Solving the continuous equality:

\[
\mu(n,R)=1
\]

gives:

\[
\boxed{
R^\star
=
n-\frac12.
}
\]

But \(R\) is an integer lattice radius.

Because \(2n\) is even and \(2R+1\) is odd:

\[
\boxed{
\mu(n,R)\neq1
\quad
\text{for every integer }n\ge1,\ R\ge0.
}
\]

The exact discrete regimes are:

\[
\boxed{
R\le n-1
\Longrightarrow
\mu(n,R)>1,
}
\]

and:

\[
\boxed{
R\ge n
\Longrightarrow
\mu(n,R)<1.
}
\]

### Proof

\[
\mu(n,R)>1
\iff
2n>2R+1.
\]

For integer \(R\), this is equivalent to:

\[
R\le n-1.
\]

Similarly:

\[
\mu(n,R)<1
\iff
2n<2R+1
\iff
R\ge n.
\]

Equality would require an even integer to equal an odd integer and is impossible.

QEC.

### Meaning

\[
R^\star=n-\frac12
\]

is a boundary between two allowed lattice stages.

It is not itself an occupied lattice stage.

---

## 17. Corollary: Monotonic Dimension and Radius Laws

For fixed \(R\):

\[
\boxed{
\mu(n+1,R)-\mu(n,R)
=
\frac{2}{2R+1}
>0.
}
\]

The metric grows linearly with dimension.

For fixed \(n\):

\[
\boxed{
\mu(n,R+1)-\mu(n,R)
=
-\frac{4n}
{(2R+1)(2R+3)}
<0.
}
\]

The metric decreases strictly with aperture radius while the no-wrap condition remains satisfied.

As \(R\rightarrow\infty\) along expanding carriers:

\[
\mu(n,R)
\sim
\frac nR.
\]

QEC.

---

## 18. Main Theorem

Let:

\[
\mathbb T_{n,L}
=
(\mathbb Z/L\mathbb Z)^n
\]

be the unweighted nearest-neighbor periodic lattice with:

\[
n\ge1,
\qquad
L\ge4
\]

even.

Let \(A\) be its adjacency carrier and \(\Pi_S\) a cut projector.

Then:

### A. Interface/operator identity

\[
\boxed{
I_A(S)
=
[\Pi_S,[\Pi_S,A]]
=
\Pi_SAQ_S+Q_SA\Pi_S.
}
\]

### B. Exact interface measure

\[
\boxed{
\iota(S)
=
\frac12\lVert I_A(S)\rVert_F^2.
}
\]

### C. Global maximum

\[
\boxed{
\max_S\iota(S)
=
nL^n,
}
\]

attained by the parity cut at rank:

\[
\boxed{
r=\frac{L^n}{2}.
}
\]

### D. Equal-rank shape leverage

For the parity and half-slab cuts:

\[
\boxed{
\frac{\iota(S_{\rm parity})}
{\iota(S_{\rm slab})}
=
\frac{nL}{2}.
}
\]

### E. Rank insufficiency

\[
\boxed{
\text{rank does not determine interface}.
}
\]

The rank quotient erases shape residue whose parity/slab contrast grows linearly in \(n\) at fixed \(L\).

### F. Local aperture law

For an axis-aligned window of radius \(R\) satisfying:

\[
2R+1<L,
\]

\[
\boxed{
\mu(n,R)
=
\frac{\operatorname{Int}(C_R)}
{\operatorname{Res}(C_R)}
=
\frac{2n}{2R+1}.
}
\]

### G. Discrete crossover

\[
\boxed{
R\le n-1
\Rightarrow
\mu>1,
\qquad
R\ge n
\Rightarrow
\mu<1.
}
\]

The formal equality occurs at:

\[
R^\star=n-\frac12,
\]

between integer lattice stages.

### Proof

Parts A and B are Lemmas 1 and 2.

Part C is Theorem 13A.

Part D is Theorem 13B.

Part E is the equal-rank collision corollary.

Part F is Theorem 13C.

Part G is Theorem 13D.

Therefore the complete result holds.

QEC.

---

## 19. Operational Interpretation Gate

The exact combinatorial regimes are:

\[
\mu>1
\quad\text{and}\quad
\mu<1.
\]

One may name them:

\[
\texttt{INTERFACE\_DOMINANT}
\]

and:

\[
\texttt{BULK\_RESOLUTION\_DOMINANT}.
\]

The more intuitive labels:

- coupled and blind;
- resolved and decoupled;
- overthinking regime;

require an additional semantic bridge.

To justify those labels, an application must prove:

1. crossing edges measure operative coupling;
2. retained sites measure operative resolution;
3. the two counts are commensurable under the chosen unit;
4. lower interface-to-resolution ratio implies the claimed loss of coupling;
5. task performance or descendant behavior changes at the predicted transition.

Without that packet:

\[
\mu<1
\]

means only:

> the cut has fewer crossing edges than retained vertices.

It does not mean literal disconnection:

\[
\operatorname{Int}(C_R)>0
\]

throughout the no-wrap domain.

---

## 20. Rank Sweep and Radius Sweep Are Distinct Apertures

The rank sweep varies:

\[
r=|S|
\]

over a fixed carrier and asks how much interface a cut of that size can carry.

The radius sweep varies:

\[
R
\]

inside one declared shape family:

\[
C_R.
\]

They are not the same parameterization.

Their relationship is:

\[
|C_R|
=
(2R+1)^n.
\]

The rank sweep permits many shapes at one rank.

The radius sweep selects one axis-aligned local shape at each radius.

Therefore:

\[
\boxed{
\text{rank sweep}
\neq
\text{radius sweep}.
}
\]

The fact that both expose interface loss under coarse scalarization is a shared mechanism read, not an identity of experiments.

---

## 21. Random Search Boundary

If a random half-rank search observes:

\[
\iota_{\rm random}
=
0.69\,|E|,
\]

while the parity construction gives:

\[
\iota_{\rm parity}
=
|E|,
\]

then:

\[
0.69
\]

characterizes that search procedure, sampling budget, or sample family.

It is not a lattice invariant.

The exact lattice optimum is already proved by the parity construction.

Random failure to find it is evidence about search aperture, not about the maximum.

---

## 22. Five-Dimensional Ball-Volume Boundary

Let:

\[
V_n
=
\frac{\pi^{n/2}}{\Gamma(n/2+1)}
\]

be the Euclidean unit \(n\)-ball volume constant.

Its known low-dimensional peak does not force a peak in:

\[
\mu(n,R)
=
\frac{2n}{2R+1},
\]

because \(\mu\) is derived from a discrete axis-aligned cube with nearest-neighbor edge boundary.

Likewise, for a Euclidean ball of radius \(r\):

\[
\frac{\operatorname{Area}(\partial B_r^n)}
{\operatorname{Vol}(B_r^n)}
=
\frac nr.
\]

At fixed half-volume inside a normalized container, the factor involving \(V_n\) enters through an \(n\)-th root and need not preserve the peak of \(V_n\) itself.

Therefore:

\[
\boxed{
\text{the five-dimensional volume peak does not descend automatically to interface/resolution}.
}
\]

The absence of a peak is an honest negative result.

Theorem 13 does not seat five as a special interface dimension.

---

## 23. Spacetime-Cone Application Boundary

The periodic lattice used above is:

- undirected;
- spatially symmetric;
- translation invariant;
- equipped with an axis-aligned \(\ell_\infty\) window.

That window is a cube.

It is not yet a spacetime cone.

A spacetime-cone application must additionally define:

1. a distinguished time coordinate;
2. directed causal edges;
3. a future, past, or double-cone order;
4. causal layers;
5. the cone interior;
6. the lateral, initial, and terminal boundary components;
7. which boundary edges count as coupling;
8. which events count as resolution;
9. how periodic spatial directions interact with nonperiodic time;
10. the transport from the cube control to the cone carrier.

Let a candidate causal cone be:

\[
\mathcal K_R(a)
=
\{x:x\text{ is causally reachable from }a\text{ within }R\text{ steps}\}.
\]

Its metric must be recomputed:

\[
\mu_{\rm cone}(n,R)
=
\frac{|\partial_{\rm causal}\mathcal K_R|}
{|\mathcal K_R|}.
\]

No theorem permits substituting:

\[
\mu_{\rm cone}(n,R)
=
\frac{2n}{2R+1}
\]

without proving that the causal cone has the same layer and boundary counts as the cube.

Thus:

\[
\boxed{
\text{periodic-cube theorem}
\not\Rightarrow
\text{spacetime-cone theorem}.
}
\]

The cube law is the exact baseline against which a cone law can be compared.

---

## 24. Current PIE Seating

The current PIE interface measurement registry contains:

\[
m_2
=
\text{interface leverage},
\]

and:

\[
m_3
=
\mu(n,R).
\]

They are registered descendants of runtime closure:

\[
\operatorname{Parent}(m_k)=F.
\]

The registry correctly prevents parentless scratchpad claims.

Before Theorem 13, their source state was carried session provenance.

Theorem 13 now supplies an exact formal proof for:

- the half-rank global maximum;
- the parity/slab leverage law;
- the rank/interface collision;
- the local-window interface law;
- the discrete crossover.

The following remain external to the proof:

- empirical replay of the missing interface-across-dimension script;
- the physical-observer interpretation;
- the overthinking interpretation;
- the spacetime-cone transport;
- any claim that dimension five is special here.

The main theorem seat is therefore:

\[
\boxed{
\texttt{ACCEPTED\_WITH\_APPLICATION\_RESIDUE}.
}
\]

---

## 25. Mandatory Formal Test Packet

Any runtime or physical application of Theorem 13 must export:

\[
\mathcal T_{13}
=
(T_{\rm carrier},T_{\rm projector},T_{\rm interface},
T_{\rm rank},T_{\rm parity},T_{\rm slab},T_{\rm window},
T_{\rm crossover},T_{\rm shape},T_{\rm search},
T_{\rm cone},\operatorname{Prov},\rho).
\]

### Carrier Test

Record:

\[
n,\quad L,\quad N=L^n,
\]

the adjacency rule, degree, edge count, weights, and periodicity.

Reject the simple-graph formula when \(L=2\) unless parallel-edge conventions are explicitly retained.

### Projector Test

Verify:

\[
\Pi_S^2=\Pi_S,
\qquad
Q_S=I-\Pi_S,
\qquad
\Pi_SQ_S=0.
\]

### Interface Test

Compute both:

\[
|\partial S|
\]

and:

\[
\frac12\lVert[\Pi_S,[\Pi_S,A]]\rVert_F^2.
\]

Require exact equality.

### Rank Test

Record:

\[
\operatorname{rank}\Pi_S=|S|
\]

separately from interface.

Include at least two equal-rank, unequal-interface shapes.

### Parity Test

Require even \(L\).

Verify that every edge flips parity and:

\[
\iota(S_{\rm parity})=nL^n.
\]

### Slab Test

Verify:

\[
|S_{\rm slab}|=\frac N2
\]

and:

\[
\iota(S_{\rm slab})=2L^{n-1}.
\]

### Window Test

Keep interaction radius fixed at one.

Record aperture radius \(R\) separately.

Require:

\[
2R+1<L.
\]

Verify:

\[
|C_R|=(2R+1)^n
\]

and:

\[
\iota(C_R)=2n(2R+1)^{n-1}.
\]

### Crossover Test

Test adjacent stages:

\[
R=n-1
\]

and:

\[
R=n.
\]

Require:

\[
\mu(n,n-1)>1
\]

and:

\[
\mu(n,n)<1.
\]

Do not report \(R^\star=n-\tfrac12\) as an executed lattice state.

### Shape Test

At fixed \(n,L,r\), vary shape while preserving rank.

Carry the interface spread as shape residue.

### Search Test

Separate:

- analytic optimum;
- exhaustive optimum;
- random-search best;
- sampling budget;
- shape family.

### Cone Test

Before making a spacetime claim, define the directed causal carrier and recompute all counts from its own layers.

### Provenance

The packet must link:

\[
A
\to
\Pi
\to
I_A
\to
\iota
\to
\mu
\to
\text{interpretation}.
\]

No interpretive label may replace a missing edge in this chain.

---

## 26. Falsification

The theorem or one of its applications is falsified if:

- the declared even \(L\ge4\) torus is not \(2n\)-regular;
- its edge count differs from \(nL^n\);
- the double commutator differs from the PIE cross-interface block;
- an unweighted undirected cut edge does not contribute two unit cross-block entries;
- the Frobenius interface read differs from the cut count;
- a cut exceeds the upper bound \(2n\min(r,N-r)\);
- the even-torus parity cut fails to cross every edge;
- the half slab has boundary other than \(2L^{n-1}\);
- the parity/slab ratio differs from \(nL/2\);
- interface is uniquely recovered from rank despite an equal-rank collision;
- a no-wrap cube has volume other than \((2R+1)^n\);
- its boundary differs from \(2n(2R+1)^{n-1}\);
- \(\mu\) differs from \(2n/(2R+1)\) under the declared definitions;
- an integer lattice stage satisfies \(\mu=1\);
- a cube formula is promoted to a causal-cone law without a carrier-preserving derivation.

---

## 27. Explicit Nonclaims

Theorem 13 does not claim:

- that rank is useless;
- that every half-rank cut is maximal;
- that parity and slab span the complete shape fiber;
- that \(nL/2\) is the maximum possible ratio between all half-rank cuts;
- that a random search must find the parity cut;
- that a reported 69 percent random result is universal;
- that \(L\) is absent from the admissibility conditions;
- that the aperture radius is the interaction radius;
- that \(\mu<1\) means zero coupling;
- that \(\mu>1\) proves blindness;
- that \(\mu<1\) proves overthinking;
- that every physical observer is represented by an axis-aligned lattice cube;
- that the lattice dimension is automatically spatial, temporal, or spacetime dimension;
- that an undirected torus is a causal cone;
- that the five-dimensional Euclidean ball-volume peak appears in this metric;
- that dimension five is special under the proved interface law;
- that the theorem proves any ontology;
- that Epoch 13 proves Theorem 13 by sharing its number.

---

## 28. Minimal QEC Packet

\[
\boxed{
\begin{aligned}
&\textbf{Carrier:}
&&\mathbb T_{n,L}=(\mathbb Z/L\mathbb Z)^n,\quad N=L^n.\\
&\textbf{Edges:}
&&|E|=nL^n.\\
&\textbf{Projector:}
&&\Pi_S=\operatorname{diag}(1_S),\quad Q_S=I-\Pi_S.\\
&\textbf{Interface:}
&&I_A=[\Pi_S,[\Pi_S,A]]
=\Pi_SAQ_S+Q_SA\Pi_S.\\
&\textbf{Measure:}
&&\iota(S)=|\partial S|
=\frac12\lVert I_A\rVert_F^2.\\
&\textbf{Bound:}
&&\iota(S)\le2n\min(|S|,N-|S|)\le nN.\\
&\textbf{Parity:}
&&|S_{\rm parity}|=N/2,\quad\iota(S_{\rm parity})=nL^n.\\
&\textbf{Slab:}
&&|S_{\rm slab}|=N/2,\quad\iota(S_{\rm slab})=2L^{n-1}.\\
&\textbf{Leverage:}
&&\Lambda_{\rm shape}(n,L)=nL/2.\\
&\textbf{Rank collision:}
&&|S|=|T|\not\Rightarrow\iota(S)=\iota(T).\\
&\textbf{Window:}
&&|C_R|=(2R+1)^n,\quad 2R+1<L.\\
&\textbf{Window interface:}
&&\iota(C_R)=2n(2R+1)^{n-1}.\\
&\textbf{Metric:}
&&\mu(n,R)=\frac{2n}{2R+1}.\\
&\textbf{Discrete crossover:}
&&R\le n-1\Rightarrow\mu>1,\quad R\ge n\Rightarrow\mu<1.\\
&\textbf{Cone boundary:}
&&\text{cube law}\not\Rightarrow\text{spacetime-cone law}.
\end{aligned}
}
\]

---

## Final Compression

On an even periodic lattice, the PIE interface operator is the cut:

\[
\boxed{
|\partial S|
=
\frac12
\left\|
[\Pi_S,[\Pi_S,A]]
\right\|_F^2.
}
\]

The interface is globally maximal at half rank, but half rank does not determine it.

A checkerboard and a contiguous slab occupy the same number of sites while their interfaces differ by:

\[
\boxed{
\frac{nL}{2}.
}
\]

Dimension therefore amplifies shape information erased by the rank quotient.

For a no-wrap local cube of aperture radius \(R\), with interaction radius still fixed at one:

\[
\boxed{
\mu(n,R)
=
\frac{\text{interface}}{\text{resolution}}
=
\frac{2n}{2R+1}.
}
\]

The equality boundary:

\[
R^\star=n-\frac12
\]

lies between lattice stages:

\[
R\le n-1\Rightarrow\mu>1,
\qquad
R\ge n\Rightarrow\mu<1.
\]

This proves the periodic-lattice law.

It does not yet prove the spacetime-cone reading.

Or:

> Rank tells you how much was selected. The interface tells you how it was arranged. Dimension makes the difference harder to ignore.

Quite evidently cabbage.

QEC.
