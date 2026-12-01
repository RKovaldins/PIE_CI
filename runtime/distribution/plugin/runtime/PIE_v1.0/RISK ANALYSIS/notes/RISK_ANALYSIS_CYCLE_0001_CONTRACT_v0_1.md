# Risk Analysis Cycle 0001 Contract v0.1

## Ask class

Derive a domain-neutral risk-analysis theorem from PIE's recoverability and residue rules, then instantiate it as an executable invariant-to-risk projection.

## Inputs

One `pie-risk-operational-invariant-pack-v0.1` containing:

1. a domain binding;
2. one or more operational invariants;
3. at least one admitted pressure or explicitly seeded risk;
4. optional risk-category rules;
5. optional likelihood models.

Operational invariants are demands, not claims of absolute truth. For example:

\[
\text{monthly income}\ge x
\]

may be an invariant because falling below \(x\) makes a required payment impossible.

## Projection

For invariant \(I_i\) and admitted pressure \(p_j\), the runner emits a possible risk only when the pressure targets the invariant's observable metric or explicitly names the invariant.

The emitted risk must preserve:

- parent invariant identity and digest;
- pressure identity;
- violation predicate;
- consequence/end state;
- category derivation route;
- likelihood state;
- carried residue.

## Category rule

An explicitly supplied category may classify a risk by invariant, metric, scope, pressure kind, or end state.

If no category rule matches, the runner derives a category from the invariant scope and consequence. That derivation is lawful but is carried as `category_auto_derived` until a domain owner accepts the taxonomy.

## Closure conditions

### Accepted

- every risk has a valid parent invariant;
- every parent digest matches;
- every violation predicate is the complement of the protected comparator;
- every risk has an admitted pressure or explicit seed;
- categories do not erase risk identities.

### Accepted with residue

The structural route is valid, but one or more nonfatal seats remain open, including:

- `likelihood_unseated`;
- `category_auto_derived`;
- `pressure_coverage_not_claimed_complete`.

### Rejected

Reject when ancestry, predicate inversion, provenance, or required typed fields fail.

## Negative control

The Cycle 0001 runner removes one risk's parent invariant identity. The corrupted catalog must be rejected with `parent_invariant_missing`.

## PIE mapping

- **Expand** — admit demands, invariants, pressures, categories, and seeds.
- **Select** — validate one exact invariant pack.
- **Project** — derive risk receipts and category quotients.
- **Close** — recover parent invariants and issue a typed closure verdict.

Runtime mapping:

- **Generate** — generate violation descendants.
- **Sort** — group risks without erasing distinct ancestry or consequences.
- **Recover** — reconstruct every parent invariant from each risk receipt.
- **Compile** — seat a reusable risk catalog and expose calibration/monitoring routes.

