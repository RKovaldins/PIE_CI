# Initial prompt for a fresh PIE session

Paste the prompt below into a fresh session. It contains the calibration task; nothing needs filling in.

```text
Your first task is to operate PIE, not explain its architecture.

Construct a small, real calibration pile named fresh_session_calibration_v0_1 that answers:

What connects an operation's declaration, its executable realization, and its returned consequence in this installed system?

Use the existing pile-construction tool, ConstructPile, through the PIE gateway. The pile must retain those three distinct objects, their source ancestry, and the interfaces connecting them. Ground the connection in one existing executed tool-path, not a hypothetical example.

First read the installed pie-host-runtime skill. Check pie_status and Serena's initial_instructions/get_current_config. Use the existing shared Serena connection. Resolve this machine's actual workspace and plugin bindings; use Serena for targeted source retrieval rather than crawling the repository.

The starting evidence is already in the PIE v2 workspace:
  runs/pie_all_tools_cold_proof_v0_1.json
  piles/same_same_coordinate_grid_v0_1/ALL_TOOLS_EXPOSURE_UPDATE_v0_1.json

Recover the pile_factory_actual_return check and its referenced evidence. Use the current ConstructPile declaration returned by pie_prepare_request as the live input contract. Keep historical proof and current declaration distinguishable; if their source bindings differ, retain that difference rather than pretending the older run tested today's bytes. Read only the relevant records.

Call pie_prepare_request with this construction demand. Fill the returned specification and source ports yourself from the recovered evidence and current hashes. Source contribution, your inference and this request's connection remain separate. Do not invent context.obligation or pre-fill candidate test results with success claims. Follow next_action, authorize the requested construction, and execute it. A returned form or catalogue is not the finished task. If a binding is missing, recover it through the installed tools; ask me only for information genuinely unavailable from the supplied sources.

Save the actual produced pile and its construction/execution receipt under runs/fresh_session_calibration_v0_1 in the current workspace. Preserve existing files if that location has already been used. Return the observed consequence through pie_return_result with the correct active cell and transaction. Retain any open fiber or residue; do not launch a core/plugin update or execute a carried child.

Finish by showing me the pile location, the exact tool-path that ran, one source-backed connection it recovered, and the returned closure/residue. Keep the report short. Do not substitute prose for execution.

Begin now.
```
