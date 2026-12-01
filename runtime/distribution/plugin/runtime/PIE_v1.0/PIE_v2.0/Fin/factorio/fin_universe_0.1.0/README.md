# Fin Universe Carrier 0.1.0

This is the first concrete Factorio carrier for Fin. It does not spawn agents
or call factory entities agents. It observes ordinary factories inside bounded
apertures and gives persistent connected structures lineage. Birth,
continuation, split, fusion, and dissolution are recovered from changes in the
factory graph.

The aperture terminal is a boundary. The mod is the world lane: it exposes
typed snapshots, revalidates a selected multi-entity blueprint against the live
Factorio generation, projects ghosts, lets construction robots materialize the
structure, and closes only after deferred audit. Candidate generation, Hessian
collision and training remain in the external PIE/Torch observer lane.

The command surface is loopback RCON:

```text
/fin-universe {"op":"connect","session":"<32 lower-case hex>"}
/fin-universe {"op":"apertures","session":"..."}
/fin-universe {"op":"observe","session":"...","terminal_unit":123}
/fin-universe {"op":"cat","session":"...","terminal_unit":123}
/fin-universe {"op":"propose","session":"...","terminal_unit":123,
  "expected_generation":4,"proposal_id":"...","action_id":"..."}
/fin-universe {"op":"blueprint","session":"...","terminal_unit":123,
  "expected_generation":4,"proposal_id":"...","blueprint":{"name":"...","cells":[...]}}
/fin-universe {"op":"deconstruct","session":"...","terminal_unit":123,
  "expected_generation":5,"proposal_id":"...","unit_numbers":[456,457],
  "reason":"replace failed descendant"}
/fin-universe {"op":"research","session":"...","terminal_unit":123,
  "technology":"automation"}
```

`observe` exports time-readable entity state: recipe and mining progress,
completed crafts, inventories, belt-line contents, fluids, electric/logistic
network identities, train state, and Fin authorship. The external observer
compares snapshots separated by game ticks. Only production counters on
proposal-owned entities are directly credited to that proposal.

Deconstruction is restricted to Fin-authored units. The world places ordinary
deconstruction orders; construction robots carry the recovered items to the
aperture's storage face. A timeout cancels the order and pulls the operation
back. Player structures remain ancestry and cannot be removed through this
endpoint.

Research selection is a force action, not a cheat unlock. Fin may queue a
technology whose prerequisites Factorio reports as complete; the same labs,
science packs, research time, and force technology state still govern closure.

Every Close decision is appended to
`script-output/fin-universe/receipts.jsonl`. Sequence links are causal within a
save-state branch; rerunning an older save creates another branch in the same
append-only development log. This is not a cryptographic attestation.
