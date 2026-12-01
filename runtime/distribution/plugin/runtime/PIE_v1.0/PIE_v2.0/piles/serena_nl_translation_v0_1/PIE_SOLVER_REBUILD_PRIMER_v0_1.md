# PIE Solver Rebuild Primer v0.1

External construction reference: Szeider, *MCP-Solver: Integrating Language
Models with Constraint Programming Systems*, arXiv:2501.00539v2.

The paper supplies implementation discipline, not PIE constraints.  The future
solver model is compiled from a frozen newest core, newest operators, PIE v2
architecture, and the completed plugin-continuity pile:

\[
(K^\star,\mathcal O^\star,A^{v2},\Sigma^\star)
\xrightarrow{\operatorname{Tok}_{10}+Sort_2+\mathfrak U}
\{P_i\}_{i=1}^n\oplus\rho
\xrightarrow{\tau_{Z3}}
\{M_i\}_{i=1}^n.
\]

Each `P_i` is a typed operation/constraint packet.  Each `M_i` is one small,
complete Z3 Python item with explicit dependencies, authority owner, parent
hashes, and exported readout variables.  No monolithic generated program is
admitted.

## Required construction route

1. Freeze hashes of `K*`, `O*`, the PIE v2 architecture packet, and the finished
   pile.  A changing pile cannot be its own compilation authority.
2. Tokenize sources losslessly.  Unbound prose remains residue; it is not fed
   silently into Z3.
3. Sort packets by owner, type, dependency, positive domain, invariant, return,
   and residue.
4. Compile one item at a time.  Before mutation, validate Python AST syntax,
   allowed calls/imports, symbol dependencies, dictionary update discipline,
   required solve/export calls, and PIE authority/lineage fields.
5. Apply an item only after validation.  Failed candidates leave the live model
   unchanged and return structured diagnostics.
6. Solve in an isolated process with a timeout and no filesystem or network
   authority.
7. Return one standardized face:
   `(status, satisfiable, values, objective, solve_time, success, message,
   residue, model_digest, anchor_hashes)`.
8. Give an independent reviewer only the source problem packet, compiled model,
   solution, and anchor hashes.  It returns `correct`, `incorrect`, or `unknown`.
9. Stop after review.  An incorrect/unknown result becomes a carried child; it
   does not authorize an unlimited self-repair loop.

## PIE additions beyond the paper

- Every item names its core/operator owner and recovery projection.
- `Sigma+` and `Sigma-` are compiled together and checked on `Fix(J_H)`.
- Epoch-6 pullback may recover presentation, never reverse causation.
- Epoch-7 turtle tests prevent a stable label from impersonating an invariant.
- Epoch-9 positive dispatch makes an off-domain operator undefined rather than
  surrounding it with growing negative prose.
- Epoch-10 token receipts preserve spans, ambiguities, and unbound tokens.
- The PIEplugin and PIEsolver Z3 projections must be independently compiled and
  compared through the typed `chi_PS` coordinates before promotion.

This primer does not rebuild or promote the solver.  It fixes the compiler and
validation contract required for that later update.

