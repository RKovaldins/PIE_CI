Proposed Orchestrator (draft)
=============================

Location:
- orchestrator/proposed_orchestrator

Summary:
- One-shot orchestrator that reads a manifest and runs lane runner scripts in parallel,
  then runs a collision script if lanes succeed.
- Writes structured receipts to: orchestrator/log/<timestamp>/

Quick start (dry run):
- From repository root:
  python orchestrator/proposed_orchestrator/orchestrator.py --manifest orchestrator/proposed_orchestrator/manifest.yaml --dry-run

To run a real orchestration:
- From repository root:
  python orchestrator/proposed_orchestrator/orchestrator.py --manifest orchestrator/proposed_orchestrator/manifest.yaml

Notes:
- The seed task will copy the sample invariant pack to:
  CABBAGE UNIVERSE/examples/exact_transport_ring/invariant_pack.json
  and then invoke CABBAGE UNIVERSE/run_vertical_slice.py
- This is a draft meant for review; it intentionally uses subprocess to invoke existing runner scripts so it integrates with current PIE code without refactoring them.
