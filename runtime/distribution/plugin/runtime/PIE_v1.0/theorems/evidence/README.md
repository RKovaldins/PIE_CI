# Convergence-Signal Evidence

This folder indexes the current `.py` evidence surface for the convergence pattern exported by Theorems 2 and 3.

It is not the only place evidence lives.
It is the GitHub-facing index for the scripts that matter most right now.

---

## Core local evidence

### Reusable filter object

- `../../other/tail_end_filter_v0_1.py`

This is the reusable robust tail-end updater.
It carries:

- RANSAC-style inlier filtering
- covariance-weighted update
- explicit process floor
- visible covariance trace

### Minimal demo

- `../../other/tail_end_filter_demo_v0_1.py`
- run output:
  - `../../other/runs/tail_end_filter_demo_v0_1.json`

This is the shortest executable evidence split:

- no persistent disturbance admitted -> covariance collapses
- persistent disturbance admitted -> covariance approaches a nonzero floor

That is the cleanest toy face of the tail-end signature currently packaged in the repo.

---

## Runtime evidence inside Lane B

### Local recovery map / residual fixed point

- `../../EPOCH 11/runner/run_lane_b_cycle_6_local_dynamics_v0_1.py`
- receipt:
  - `../../EPOCH 11/research/cycle_0006/LANE_B_CYCLE_6_LOCAL_DYNAMICS_v0_1.md`

### Stationary tail pass

- `../../EPOCH 11/runner/run_lane_b_cycle_7_stationary_tail_v0_1.py`
- receipt:
  - `../../EPOCH 11/research/cycle_0007/LANE_B_CYCLE_7_STATIONARY_TAIL_v0_1.md`

### Stable recurrence / tail-end readout

- `../../EPOCH 11/runner/run_lane_b_cycle_10_stable_recurrence_readout_v0_1.py`
- exported descriptor:
  - `../../EPOCH 11/exports/LANE_B_CYCLE_10_DESCRIPTOR_v0_1.json`

These convert the convergence pattern from toy local evidence into executed observer-side runtime evidence.

---

## Boundary

These scripts are evidence surfaces.

They are not by themselves:

- global ontology proofs
- automatic nature-seat proofs
- replacements for the canonical theorem objects
