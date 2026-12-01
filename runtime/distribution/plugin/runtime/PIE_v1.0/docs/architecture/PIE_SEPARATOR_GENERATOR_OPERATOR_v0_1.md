# PIE Separator Generator Operator v0.1

## Direct read

\[
oxed{
\Sigma_\star
=
\operatorname{SeparatorGenerator}_{\mathcal A}
}
\]

\[
oxed{
\Sigma_\star(U_t,\mathcal A_{m adm},\mathcal W_t)
=
rg\min_{O\in\mathcal A_{m adm}}
\left\{
|K_O|
\;:\;
ho(K_O)=0
\land
O	ext{ partitions }U_t
\land
\exists w\in\mathcal W_t
	ext{ separating admitted classes under the active quotient}
ight\}
}
\]

Where:

\[
U_t=
	ext{the unresolved same-same survivor set.}
\]

Its output seat is:

\[
\Sigma_\star
\mapsto
(O_\star,\Pi_{m sep},R_{m sep},ho_{m carried}).
\]

## What it is not

`Sort_2` does **not** generate the missing separator operator.
It classifies descendants that already have enough form:

\[
\operatorname{Sort}_2(A)
=
(	ext{same-op classes},	ext{real distinctions},	ext{ancestry edges},	ext{sort residue}).
\]

So the separator parent sits upstream of `Sort_2`.

## Operator law

If:

\[
|M(r)|>1,
\]

then the honest next move is not another description of ambiguity.
It is:

\[
oxed{
\operatorname{Derive}(\Sigma_\star)
}
\]

and only then, downstream:

\[
\Sigma_\star
	o
	exttt{separator\_search}.
\]

## Repository seat

- parent operator: `SeparatorGenerator`
- child surface: `separator_search`
- canonical role: `partition surviving classes`
- active kernel name: `separator_generation_kernel`
