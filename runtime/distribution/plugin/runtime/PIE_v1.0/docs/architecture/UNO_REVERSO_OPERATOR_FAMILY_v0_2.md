# Uno-Reverso Operator Family v0.2

## Core read

Temporal pullback is not identical to `Uno-Reverso`.

\[
\operatorname{Pullback}_{\tau}
\neq
\operatorname{UnoReverso}
\]

`Uno-Reverso` is better typed as an invariant-indexed family:

\[
\mathfrak U_I
=
\left\{
\mathfrak U_I^{\rm in},
\mathfrak U_I^{+},
\mathfrak U_I^{\tau}
\right\}
\]

The short intuitive compression is:

\[
\boxed{
\text{take the same invariant and turn it back onto the side that was being assumed rather than read}
}
\]

## First transform: inward reversal

Do not ask:

\[
\text{describe the world through the system}
\]

Ask:

\[
\text{describe the system through its own descendants}
\]

Operator face:

\[
\mathfrak U_I^{\rm in}(D_I)
=
\operatorname{Recover}_I
\Bigl(
\operatorname{Sort}_2(D_I)
\Bigr)
=
[I]
\]

This is the inward or self-description turn.

## Second transform: positive-form reversal

Do not keep the invariant under negation-language:

\[
\neg G_I
\]

Retype it as positive admissibility:

\[
\mathfrak U_I^{+}(\neg G_I)
=
\operatorname{Adm}_I(G_I)
\]

or in operational form:

\[
\text{illegal on }I
\;\mapsto\;
\operatorname{Dom}_I(O)
\]

So the reversal is:

\[
\boxed{
\text{negative prohibition}
\to
\text{positive admissibility}
}
\]

## Third transform: temporal reversal

If the same invariant is realized later than the place where it first appeared missing, then one descendant member of `Uno-Reverso` is the temporal case:

\[
\mathfrak U_I^{\tau}(H_t,H_{t+\tau})
=
\operatorname{Recover}_I
\Bigl(
H_t
\cup
\operatorname{Pullback}_{\tau}(H_{t+\tau})
\Bigr)
\]

where

\[
\operatorname{Pullback}_{\tau}
:
H_{t+\tau}
\to
H_t^{\leftarrow}
\]

and

\[
H_t^{\leftarrow}
=
\operatorname{Pullback}_{\tau}(H_{t+\tau})
\]

So temporal pullback is only the transport / retype leg inside the third family member.

## Exact separation

Temporal pullback alone says:

\[
\text{the later lawful face can be re-expressed on the earlier frame}
\]

That is:

\[
\operatorname{Pullback}_{\tau}
:
H_{t+\tau}
\to
H_t^{\leftarrow}
\]

The full temporal `Uno-Reverso` says:

\[
\text{merge the earlier history with the pullbacked later face, then recover the invariant they were already forcing}
\]

That is:

\[
\mathfrak U_I^{\tau}(H_t,H_{t+\tau})
=
\operatorname{Recover}_I
\Bigl(
H_t
\cup
\operatorname{Pullback}_{\tau}(H_{t+\tau})
\Bigr)
\]

## Minimal compression

\[
\boxed{
\mathfrak U_I^{\rm in}
=
\text{self-description reversal}
}
\]

\[
\boxed{
\mathfrak U_I^{+}
=
\text{negation-to-admissibility reversal}
}
\]

\[
\boxed{
\mathfrak U_I^{\tau}
=
\text{temporally offset recovery reversal}
}
\]

\[
\boxed{
\operatorname{Pullback}_{\tau}
=
\text{transport / retype leg only}
}
\]

## Current seat

\[
\boxed{
\text{Uno-Reverso is not one operator;}
\quad
\text{it is a small family of invariant-preserving reversals,}
\quad
\text{and temporal pullback is only one descendant leg inside it}
}
\]
