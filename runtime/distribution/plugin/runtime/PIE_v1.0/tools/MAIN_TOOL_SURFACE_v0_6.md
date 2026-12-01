# Main Tool Surface v0.6

This extends v0.5 by seating the Latin triad translator and the operator face of the primitive generator.

## Canonical root operator entrypoints

These now exist as `.py` files directly in `PIE_v1.0/tools`:

- `run_main_core_update_tool_v0_2.py`
- `run_main_scrub_tool_v0_1.py`
- `run_main_sort_tool_v0_2.py`
- `run_main_compare_tool_v0_1.py`
- `run_main_failure_reintegrate_tool_v0_1.py`
- `run_main_law_break_tool_v0_1.py`
- `run_main_abstraction_tool_v0_1.py`
- `run_main_uno_reverso_tool_v0_1.py`
- `run_main_temporal_pullback_tool_v0_1.py`
- `run_main_hessian_tool_v0_1.py`
- `run_main_null_aperture_tool_v0_1.py`
- `run_main_perturbation_tool_v0_1.py`
- `run_main_primitive_generator_tool_v0_1.py`
- `run_main_latin_translator_tool_v0_1.py`

## Main cluster read

\[
\boxed{
\text{CoreUpdate},
\quad
\text{Scrub},
\quad
\operatorname{Sort}_2,
\quad
\mathbb P,
\quad
\operatorname{CompareRecoverably},
\quad
\operatorname{FailureReintegrate},
\quad
\operatorname{LawBreak},
\quad
\operatorname{Abstract}_Y,
\quad
\operatorname{UnoReverso},
\quad
\operatorname{Pullback}_{\tau},
\quad
\operatorname{HessianIntegrate},
\quad
\operatorname{NullAperture}_{\mathcal A},
\quad
\operatorname{Perturb},
\quad
\operatorname{Vertere}
}
\]

## Separator binding

\[
\Sigma_\star = \mathbb P\big|_{Y=\text{separator}}
\]

\[
|M(r)|>1
\Longrightarrow
\operatorname{Derive}(\mathbb P\big|_{Y=\text{separator}})
\Longrightarrow
\texttt{separator\_search}.
\]

## Operator binding

The separator face was the only bound face of the generator. `Y` is the argument, not the
executor's identity, so the operator face is seated beside it rather than as a second generator.

\[
\mathbb P\big|_{Y=\text{operator}}
\qquad
\text{base family } P_{\rm control\ shell},
\quad
\texttt{path\_admissible},
\quad
\text{positive gaps } \varnothing
\]

\[
\texttt{missing\_operator}
\Longrightarrow
\texttt{operator\_derivation}
\Longrightarrow
\operatorname{Derive}(\mathbb P\big|_{Y=\text{operator}}).
\]

## Translator binding

\[
\operatorname{Vertere}:\quad T(w)=\bigl(\rho(w),\tau(w)\bigr)
\]

\[
\rho\in\{\text{valere},\ \text{equivalentia},\ \text{esse}\},
\qquad
\tau\in\{+1,0,-1\}
\]

The relation sits in the lexeme, the position in the morphology. Latin carries both; English
carries \(\rho\) and drops \(\tau\). The directions are therefore not inverses:

\[
\text{latin}\to\text{english}
\quad
\text{quotient over }\tau,\ \text{total and lossy}
\]

\[
\text{english}\to\text{latin}
\quad
\tau\ \text{has no source} \Longrightarrow \operatorname{Derive}(\mathbb P\big|_{Y=\text{operator}})
\]

so the second direction is a target-indexed recovery and not a lookup, and it routes through the
operator face above rather than resolving locally.

The third ledger entry stays open. `esse` takes no patient, so its \(\tau=-1\) face reads zero, and

\[
N(e)=0 \not\Longrightarrow e=0
\]

names that zero a null face rather than a gap. Writing a value into it would be identity promotion
from comparator equivalence, which is the defect the ledger exists to stop.

Audit standing: `HONEST_HELPER_SCOPE_ONLY` at `SHADOW_COMPARE`, `fail_count` 0 across all six
constitution coordinates, Theorem 1 guard `PASS` with \(\Delta\operatorname{Recov}\ge 0\).
