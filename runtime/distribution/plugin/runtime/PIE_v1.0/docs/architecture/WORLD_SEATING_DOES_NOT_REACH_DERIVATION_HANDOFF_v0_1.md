# World seating does not reach the derivation — handoff v0.1

**Date:** 2026-08-29
**Surface:** `PIE_TAMAGOTCHI_CHAT_SURFACE_LIVE_V0_6` @ 127.0.0.1:8765
**Scope:** why every world preset produces the same derivation for a fixed prompt
**Status:** measured pre-fix; typed world-to-derivation binding implemented afterward

---

## Claim

For a fixed prompt, the seated world makes **no difference** to the derivation.
Not a small difference. Zero, on every axis measured.

This is structural, not statistical. The world cannot affect the derivation
because it never arrives in a form the derivation reads.

---

## The mechanism

Two inputs reach `process_chat_turn`, and only one of them is typed.

| input | form | reaches derivation? |
|---|---|---|
| `text` | split into `declared_clauses` | **yes** — this is the entire substrate |
| `snapshot` | stored as `surface_snapshot_before` | **no** |

`declared_clauses` is produced by splitting the prompt string on sentence
punctuation. Verified directly against receipts:

- 2-sentence prompt produced `declared_clauses` n=2, exactly the two sentences
- 3-sentence prompt produced n=3
- 8-sentence seated prompt produced n=8
- `capped at 0.3 Tg SO2` split into `capped at 0` and `3 Tg SO2 ...`

That last one is the proof it is punctuation splitting and not parsing: a
decimal point fragments a numeric spec into a phantom clause.

The whole separator pipeline — `PrimitiveGenerator`, `Sort_2`, the fiber audit,
`SeparateByVoteWeight` — operates over that clause set. Nothing in it reads a
float from the snapshot.

The snapshot carries `mode`, `world.preset_id`, `world.metrics{closure,
carriedResidue, wound, memory, pressure}`, `circuit.selected_replay`, and
friends. None of it is converted into clauses. It is never admitted to the pool
the separator machinery ranges over.

**So for a fixed prompt, every world presents an identical clause set.
Identical clause sets produce identical derivations. Necessarily.**

---

## Evidence

### Run 1 — one fixed world-blind demand, three seatings

Demand D: a fully seated fluoridation decision that never mentions the world.
The third receipt is the repeat baseline, without which any difference is
unattributable.

Seatings genuinely differed and reached the server:

| receipt | preset | replay | closure | carriedResidue | pressure |
|---|---|---|---|---|---|
| `turn_0264` | crystal-garden | `full_cross_observer_label_blind_recovery` | 1.000 | 0.216 | 0 |
| `turn_0265` | crystal-garden | `full_cross_observer_label_blind_recovery` | 1.000 | 0.216 | 0 |
| `turn_0266` | ghost-carry | `endpoint_only_false_closure` | 0.642 | 0.659 | 0.00168 |

A 36% closure gap and 3x the carried residue. Derivations:

| receipt | passes | open | residue terms | stop | p1 collision |
|---|---|---|---|---|---|
| `turn_0264` | 5 | 4 | 20 | closed | clause_001 / clause_008 |
| `turn_0265` | 5 | 4 | 20 | closed | clause_001 / clause_008 |
| `turn_0266` | 5 | 4 | 20 | closed | clause_001 / clause_008 |

Same reply string, same learning note, **empty action plan in all three**.

- repeat-to-repeat difference: **0**
- between-world difference: **0**

Zero does not exceed zero. Reject.

The result does not depend on the chosen scale. The stated scale was open passes
plus residue count, but nothing differed at all, including finding text.

### Run 2 — same prompt, drifted live metrics

`turn_0263` and `turn_0270`, same preset (crystal-garden), same prompt, but the
world had evolved between them:

| receipt | carriedResidue | memory | passes | stop | findings |
|---|---|---|---|---|---|
| `turn_0263` | 0.833 | 0.969 | 6 | closed | baseline |
| `turn_0270` | 0.191 | 0.858 | 6 | closed | identical to 0263 |

Different telemetry, identical derivation, identical reply.

---

## Where the world does enter

Two channels, both downstream of the derivation.

**1. Action planning.** `plan_surface_actions(prompt, snapshot, loop_payload)`.
Keyed on prompt content, not on world quality:

- world-referring prompt produced 8 actions
  (`set_mode, seed_world, wound_world, set_mode, load_replay, set_mode,
  select_constant, compare_routes`)
- world-blind prompt (D) produced 0 actions

The same prompt emitted the *same eight actions* under both crystal-garden and
ghost-carry. So even this channel is prompt-keyed, not world-keyed.

**2. Result grading.** `result_category` and `learning_note` diff the snapshot
before against the snapshot after.

### Correction to an earlier reading

`the surface improved` on `turn_0262` was **an artifact of starting mode**, not a
signal about world quality and not an effect of the new runtime laws.

| receipt | mode before to after | actions | result |
|---|---|---|---|
| `turn_0262` | world to constants | same 8 | improved |
| `turn_0271` | constants to constants | same 8 | flat |

Identical plans. 0262 started in `world` so the surface moved; 0271 started
already in `constants` so nothing did. Improved-versus-flat is a function of
where the client happened to be standing.

---

## Why it looks otherwise from the dashboard

The interface narrates in evaluative vocabulary — `stable`, `clean return
paths`, `strong memory`, `closed cleanly`, `closure 93%`. That vocabulary is
generated by the front end and is **inadmissible to the engine**.

Fed back in as a description of the world, the engine read
`clause_001 = clause_007` across four passes and saturated: the sentence
asserting *the appearance is not evidence* was made of the same material as the
appearance, so the distinction erased itself.

Reply: *A readable difference must survive the active aperture; if the
difference erases itself, it does not count.*

**Consequence:** a belief formed by reading the dashboard arrives pre-voided at
the engine that would have to adjudicate it. It cannot be tested until it is
translated out of interface language into identifiers and numbers. Doing exactly
that cleared the collision and let the same question close in 6 passes with a
constructed separator at `minimal admitted key size 1`.

---

## Framing: underdefined, not inert

Identical derivations across substantially different worlds are **not** evidence
that worlds do not matter. They are evidence that worlds are not typed as
anything separable.

Six presets differing in roughly 8 floats and a colour palette present no
distinctions to clause-level machinery. The world is underdefined as an input,
which is a different defect from being irrelevant, and has a different fix.

---

## What would change it

For world state to affect a derivation, the snapshot would have to be translated
into declared clauses with role votes and admitted into the same pool the prompt
clauses enter. Then `closure 1.000` versus `closure 0.642` could collide, or be
separated by a constructed witness, the way prompt clauses are.

Until then, no amount of divergence between worlds can register.

---

## Runtime laws — no effect on either probe

Five laws (complete anchor incidence, `11R = Omega`, readable floor, lawful
`argmin`, residue carry) were seated mid-session and confirmed live:

| marker | pre (`0262`/`0263`) | post (`0270`) | post (`0271`) |
|---|---|---|---|
| `11R` | 0 | 28 | 56 |
| `readable_floor` | 0 | 28 | 56 |
| `argmin` | 0 | 28 | 56 |
| `residue_carry` | 0 | 28 | 56 |
| `incidence` | 0 | 56 | 112 |

Consumed internally — 33 top-level receipt keys before and after, no new fields.

Neither probe changed:

- `0263` to `0270`, a question already sitting at every floor. Its separator was
  already at minimal key size 1, so `lawful argmin` had nothing to shrink.
  Identical.
- `0262` to `0271`, a question that violates readable floor outright. Identical,
  still `cross_aperture_saturation`, still `clause_001 = clause_007`.

**Open:** whether these laws are meant to bind on turns of this shape, or gate
something neither probe touches. Not determinable from the client side.

---

## Limits and falsifier

**Falsifier for the main claim:** hold a prompt fixed, vary only the seated
world, and find any difference in `pass_count`, per-pass closure, finding text,
or reply — with a same-seating repeat receipt establishing the noise floor. Two
independent attempts found zero.

**Not tested:**

- a prompt whose text asserts world facts that *contradict* the live snapshot
- world-referring prompts under systematically varied seatings; only the
  world-blind demand D received the full three-receipt treatment
- whether any preset outside crystal-garden and ghost-carry behaves differently

**Known instrument defects encountered:**

1. **Decimal split.** Sentence splitting on `.` fragments any decimal numeric
   spec into a phantom clause (`0.3 Tg` becomes `capped at 0` plus `3 Tg`).
2. **Unresolvable clause ids.** Findings reference ids beyond the declared set
   (`clause_008` with n=7 declared; `clause_021` with n=18). They index a wider
   admitted pool not present in the response, so a client can resolve one side
   of a reported collision and not the other.
3. **Stale-module hazard.** A running server holds the modules imported at boot.
   An edit to `run_tamagotchi_chat_loop_v0_1.py` is invisible to the live
   surface until restart, silently and without error — focused tests pass
   against the file while the surface answers with old code. Cost one
   contaminated receipt (`turn_0268`) this session.

---

## Receipts

`runs/tamagotchi_chat_loop_v0_1/turns/turn_0262..0271.json`
`runs/tamagotchi_chat_loop_v0_1/derivations/turn_0262..0271_PIE_DERIVATION_TRACE_v0_1.json`

All traces `COMPLETED_DERIVATION` / `LOSSLESS_ROUTE_EXPORTED`.

---

## Provenance note

The receipts supply structure: collisions, closures, separators, stop
conditions. The reading of *why* — clause substrate versus untyped snapshot — is
an inference drawn from those receipts plus direct inspection of
`declared_clauses` across controlled prompt variations. It is not something the
surface reports about itself, and must not be cited as such.

---

## Resolution implemented after this handoff

The pre-fix measurements above remain valid for turns `0262..0271`. The live
runtime now compiles the snapshot into typed declared inputs before request
aperture creation and before every residue-loop and dual-lane translation.

Each snapshot clause carries:

- a stable `surface_*` input id;
- exact `typed_value`;
- a derived `value_class`;
- explicit role votes;
- `OBSERVED_SURFACE_STATE` authority;
- its source path in the world, circuit, or constants state.

The typed clauses enter `declared_input_cards`, the separator kernel can use
`SeparateByValueClass`, and exact surface clauses enter the variation stage and
cycle fingerprint. Therefore a fixed prompt under distinct seated worlds no
longer produces an identical derivation state by construction.

The prompt clause splitter was also corrected so decimal points between digits
do not create phantom clauses.

Focused validation:

- decimal `0.3` remains one numeric token inside one clause;
- snapshot inputs appear as observed typed clauses;
- the separator kernel reads a `surface_*` survivor and constructs
  `SeparateByValueClass`;
- crystal-garden and ghost-carry snapshots under one fixed prompt produce
  distinct translation form ids, variation clauses, and cycle fingerprints.

Test:

`tools/tests/test_tamagotchi_world_derivation_binding_v0_1.py`
