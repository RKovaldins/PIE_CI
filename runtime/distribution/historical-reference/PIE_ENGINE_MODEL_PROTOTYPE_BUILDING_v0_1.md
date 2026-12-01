# ENGINE and update path for model and prototype building

This note supplements the fresh-LLM instructions in this transfer. It records a
demonstrated use of the existing PIE update path; it does not make every task an
ENGINE transaction.

## The carried process

When a request requires a model or executable prototype to be constructed and
measured, use:

\[
(R,\mathcal L,H)
\rightarrow \operatorname{PlanUpdate}
\rightarrow \operatorname{ENGINE}
\rightarrow E_i
\rightarrow W_i
\rightarrow \operatorname{Return}_i
\rightarrow \operatorname{ENGINE}_{i+1}.
\]

- \(R\) is the exact construction demand.
- \(\mathcal L\) is recovered source, contract and parent lineage.
- \(H\) is the fixed invariant and authority boundary for this transaction.
- \(E_i\) is the concrete trainer, compiler, builder, simulator, test or world
  executor required at the current stage.
- \(W_i\) is that executor's actual returned consequence.

ENGINE carries the ordered stages, admitted aperture, recoverable parent,
authority split, residue and stopping. **ENGINE is not the concrete executor.**
An ENGINE stage advances from \(W_i\), never from an executor name, an intended
action, or model-written prose saying that work occurred.

## Model construction

Keep the parent and candidate distinct:

\[
M_0 \xrightarrow{\;E_{train}\;} M_1,
\qquad
\operatorname{Compare}(M_0,M_1,D_{held}) \rightarrow C.
\]

Record the frozen parent identity and hashes, candidate identity, build or
training inputs, executor identity, produced artifacts, matched comparison
corpus, measurements, failures and unresolved residue. A bounded PASS retains
\(M_1\) as a candidate. It does not silently activate the model, rewrite the
parent, certify a world result, or promote a core successor.

The 2026-10-11 Factorio Qdom guard retraining is the first concrete witness:
the frozen parent and separately trained adapter were compared on the same held
faces; the candidate passed the declared guard and retention gates and remained
unactivated.

## Prototype construction

For a prototype, substitute the appropriate concrete builder and witness:

\[
S_0 \xrightarrow{\;E_{build}\;} P_1
\xrightarrow{\;E_{test}\;} W_1.
\]

Carry source/specification ancestry, exact build inputs, produced artifacts,
test or simulation conditions, observed outputs and residue. A passing local
prototype is not automatically a deployed plugin, installed receiver, promoted
core, or world-certified system.

## Selection and stopping

After measured returns:

\[
\operatorname{Select}(C,W)
\rightarrow
\operatorname{Project}
\rightarrow
\begin{cases}
\text{close},\\
\text{reopen current stage},\\
\text{close and carry child residue}.
\end{cases}
\]

Activation or promotion requires its own explicit authority and certificate.
Surviving integration, deployment, promotion or world-test residue is recorded
and stopped; it never authorizes itself.

## Code-base wiring example

The last model-building path wired here was:

```text
Fin/spec/FIN_DUAL_QWEN_WORLD_ARRAY_BUILD_PLAN_v0_1.md
  -> Fin/tools/prepare_resident_dual_qwen_successor_v0_1.py
  -> Fin/tools/train_qwen_guard_face_sft_v0_1.py
  -> Fin/models/factorio_player_assist_qdom_v0_1/20261011_01/Q_dom/adapter_model.safetensors
  -> runs/factorio_guard_calibration_v0_1/qdom_retraining_comparison_20261011_03/report.json
```

Recovery bindings (paths are relative to `workspace/PIE_v1.0/PIE_v2.0`):

| Artifact | SHA-256 |
|---|---|
| `Fin/spec/FIN_DUAL_QWEN_WORLD_ARRAY_BUILD_PLAN_v0_1.md` | `2580efa56dbdb0c668752c6bebfb88662223590cc1c606d2cc9b45cb1266bec4` |
| `Fin/tools/prepare_resident_dual_qwen_successor_v0_1.py` | `bb00838fda26a3d68677433d2e2ce074d41e31ed504e26194826a48495d0c9f3` |
| `Fin/tools/train_qwen_guard_face_sft_v0_1.py` | `696ce307828085b41cb63d75c22253a958816bca4ce1d1b0ec2cbbc26c681c04` |
| `Fin/models/factorio_player_assist_qdom_v0_1/20261011_01/Q_dom/adapter_model.safetensors` | `84b0ae14658c4a54f3547fd9f4a60a6bec7ad2b03a2a199113480e3fac624797` |
| `runs/factorio_guard_calibration_v0_1/qdom_retraining_comparison_20261011_03/report.json` | `f6c5a120aab270568bc0b6702fef1d12d40893eaa1f18c26f3ed7bf328a192c4` |

The transfer root's `MODEL_PROTOTYPE_RECOVERY_INDEX.json`, the plugin's
`BUNDLE_MANIFEST.json`, and `TRANSFER_MANIFEST.json` retain the source,
deployed and distribution hashes. Recover this example only when the retained
bytes match those hashes; otherwise carry a lineage mismatch. The adapter is
recovery lineage, not an activated or promoted model.

**This is the last wiring I did—one must re-wire these things for the current
code base, model/prototype target and receiving machine.**
