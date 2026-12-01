"""Build a fresh, versioned Windows PIE transfer; never install it on the sender."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

from build_plugin_bundle_v0_1 import (MODEL_PROTOTYPE_RECOVERY_ARTIFACTS,
                                      build, canonical, files, sha)
from receiver_setup_v0_1 import reseal, write

EXAMPLE_FILES = {'PLAN.md', 'PLAN.json', 'SOURCES.json', 'PILE_SPEC.json', 'AUTHOR_REQUEST.json'}
WORKFLOW_SKILLS = ('pie-host-runtime', 'pie-engine', 'pie-pile', 'pie-plan',
                   'pie-build', 'pie-verify', 'pie-update', 'pie-certify', 'pie-tools', 'pie-agents', 'pie-calibrate')
RECEIVER_SKILL_NOTE = '''

## Receiver workspace binding

In a generated receiver field, read WORKSPACE.json's roots/roles first, not its
whole runtime_source_index. Use the current cone's exact source bindings for
retrieval. Executable payload, writable field and host-local state are different
roots; a runtime reference does not imply a writable source counterpart.

Native CLI execution uses the field cwd and PIE_*_ROOT environment bindings for
plans/projects/evidence/runs/exchange/claims/inbox. Preserve explicit argv and
bind output arguments for legacy source-relative defaults; no universal rewrite
is claimed. Put owned requests/products/seals in the recorded exchange roots.
Keep Codex/OpenCode state separate and use the one shared guarded HTTP Serena.
Use current tools/forms rather than remembered handles or sender paths.
The supplied example is a demo plan only; in this situation the user supplies
local theory artifacts. It does not authorize a game build or imply acceptance.
'''
RELEASE_CASES = {
    'native_hosts': 'Both installed native hosts execute real work with separate histories.',
    'serena_cone': 'One shared guarded Serena resolves the obligation-provided exact symbol targets.',
    'assisted_plan': 'Generate/save/reload/correct the plan-only example without inferring human acceptance.',
    'planning_compare': 'A supplied common face discriminates valid/bad candidates; absent face locates a binding obligation.',
    'qwen_construction_return': 'An owned LIVE proposal is checked, materialized, executed and returned under the same construction identity.',
    'engine_continuity': 'ENGINE carries an actual work return and recovers it in a fresh client.',
    'worker_exchange': 'A worker seals owned work; the orchestrator consumes it and notices incident drift.',
    'adaptation_evidence': 'Supported transports preserve roles/authority/loss and discriminate stale or wrong-role evidence.',
    'verify_update_certify': 'Real domain comparisons and supported Hessian inputs identify corrections; Verify_2 checks the successor.',
    'paper_realization': 'Actual run evidence enters real authoring/compilation; no invented results or citations.',
    'restart_relocation': 'Clean relocated receiver, path with spaces, native restart, first delegated work/return.',
    'optional_modelica': 'Declining Modelica leaves every required path available; its prerequisite is explicit.',
}


def _portable_member(root: Path, name: str) -> Path:
    from pathlib import PurePosixPath, PureWindowsPath
    if not isinstance(name, str) or not name or '\\' in name:
        raise ValueError('Use a package-relative POSIX member')
    parsed = PurePosixPath(name)
    if parsed.is_absolute() or PureWindowsPath(name).drive or '..' in parsed.parts:
        raise ValueError('Absolute/traversal package member refused')
    path = (root.resolve() / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Package member escapes root')
    return path


def validate_example(source: Path) -> dict:
    """Check the plan package before any large runtime/model copy starts."""
    manifest = json.loads((source / 'EXAMPLE_MANIFEST.json').read_text(encoding='utf-8'))
    if manifest.get('schema') != 'pie-public-plan-example-v0.1':
        raise ValueError('Unsupported example manifest')
    rows = manifest.get('files') or []
    names = [row['path'] for row in rows]
    if len(names) != len(set(names)) or set(names) != EXAMPLE_FILES:
        raise ValueError('Example must contain exactly the declared plan-only members')
    if {p.name for p in source.iterdir()} != EXAMPLE_FILES | {'EXAMPLE_MANIFEST.json'}:
        raise ValueError('Unexpected example payload; donor/game files must not travel')
    plan = json.loads((source / 'PLAN.json').read_text(encoding='utf-8'))
    if plan.get('execution_authorized') is not False or plan.get('human_acceptance') != 'NOT_RECORDED':
        raise ValueError('Example must remain a non-executing, unaccepted draft')
    for row in rows:
        path = _portable_member(source, row['path'])
        if sha(path) != row['sha256']:
            raise ValueError('Stale example member: ' + row['path'])
        text = path.read_text(encoding='utf-8')
        if re.search(r'(?i)(?:(?<![a-z0-9])[a-z]:[\\/]|file://|/(?:home|Users)/)', text):
            raise ValueError('Sender filesystem reference in example: ' + row['path'])
    return manifest


def attach_example(source: Path, release: Path) -> dict:
    """Carry only the populated plan package, never the donor game or a venv."""
    validate_example(source)
    target = release / 'examples/tamagotchi-world'
    shutil.copytree(source, target)
    return {'path': 'examples/tamagotchi-world', 'manifest_sha256': sha(target / 'EXAMPLE_MANIFEST.json'),
            'scope': 'POPULATED_PLAN_ONLY_NOT_GAME_BUILD_OR_CERTIFICATION'}


def prepare_workspace_template(source_v2: Path, release: Path, example: dict) -> dict:
    """Retain the admitted seed, not the sender's workspace or live state."""
    members = []
    selected = [
        ('architecture/PILE_SPEC_v0_1.json', 'PIE_v2.0/architecture/PILE_SPEC_v0_1.json'),
        ('architecture/PILE_READ_v0_1.md', 'PIE_v2.0/architecture/PILE_READ_v0_1.md'),
        ('architecture/PILE_ROLE_v0_1.md', 'PIE_v2.0/architecture/PILE_ROLE_v0_1.md'),
        ('exchanges/pie_v2_research_v0_1/exchange_packet.py', 'PIE_v2.0/exchanges/pie_v2_research_v0_1/exchange_packet.py'),
    ]
    for original, destination in selected:
        source = _portable_member(source_v2, original)
        packaged = 'workspace-seed/' + destination
        target = _portable_member(release, packaged)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        members.append({'source': packaged, 'destination': destination, 'sha256': sha(target)})
    for name in ('PIE_AGENT_PROTOCOL_v0_1.md', 'PIE_AGENT_ONBOARDING_v0_1.md', 'PIE_CAPABILITIES_v0_1.json'):
        source = source_v2 / 'Fin/codex_plugin_pie_host_v0_1/assets' / name
        packaged = 'workspace-seed/PIE_v2.0/coordination/' + name
        target = release / packaged
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        members.append({'source': packaged, 'destination': 'PIE_v2.0/coordination/' + name, 'sha256': sha(target)})
    for name in sorted(EXAMPLE_FILES | {'EXAMPLE_MANIFEST.json'}):
        source = example['path'] + '/' + name
        members.append({'source': source, 'destination': 'PIE_v2.0/plans/examples/tamagotchi-world/' + name,
                        'sha256': sha(_portable_member(release, source))})
    value = {
        'schema': 'pie-receiver-workspace-template-v0.1',
        'directories': ['PIE_v2.0/piles', 'PIE_v2.0/plans', 'PIE_v2.0/projects',
            'PIE_v2.0/evidence', 'PIE_v2.0/runs', 'PIE_v2.0/coordination/claims', 'PIE_v2.0/coordination/inbox',
            'PIE_v2.0/coordination/bindings', 'PIE_v2.0/coordination/dispatches', 'PIE_v2.0/coordination/returns',
            'PIE_v2.0/coordination/inbox/projects',
            'PIE_v2.0/exchanges/pie_v2_research_v0_1/opencode/plan_workers',
            'PIE_v2.0/exchanges/pie_v2_research_v0_1/source_requests'],
        'members': members,
        'roles': {'codex_orchestrators': 1, 'opencode_workers_default': 3},
        'runtime_source_mapping': 'Runtime sources remain in the immutable release payload; a missing field counterpart is a transport obligation, not an invented file.',
        'authority_scope': 'Retained architecture snapshot; embedded historical references do not imply live receiver bindings.',
        'dependency_closure_status': 'FIRST_WORKLOAD_SEED_NOT_ALL_REPOSITORY_DOMAINS',
    }
    write(release / 'WORKSPACE_TEMPLATE.json', value)
    return value


def initialize_acceptance(release: Path) -> dict:
    ledger = {'schema': 'pie-distribution-acceptance-v0.1',
              'certificate_scope': 'UNQUALIFIED_RELEASE_CANDIDATE',
              'example_scope': 'PLAN_ONLY_NO_DONOR_GAME_PAYLOAD',
              'cases': [{'id': identity, 'requirement': text, 'status': 'NOT_RUN', 'witnesses': []}
                        for identity, text in RELEASE_CASES.items()],
              'release_certified': False}
    write(release / 'RELEASE_ACCEPTANCE.json', ledger)
    return ledger


def export_plan_example(witness: Path, witness_sha256: str, destination: Path, *, workspace_root: Path | None = None) -> dict:
    """Public projection of an ACTUAL AuthorPlan draft; no donor payload/readout."""
    if destination.exists():
        raise ValueError('Example destination exists; retain its version')
    data = witness.read_bytes()
    if hashlib.sha256(data).hexdigest() != witness_sha256:
        raise ValueError('Stale AuthorPlan witness')
    observed = json.loads(data)
    identity = str(observed.get('contract_identity', ''))
    if observed.get('passed') is not True:
        raise ValueError('Expected a passing actual planning witness')
    if identity.startswith('AuthorPlan::'):
        drafts = [r for r in observed.get('actual_results', []) if r.get('port') == 'AssistedPlanDraft' and r.get('plan_drafted') is True]
        if len(drafts) != 1:
            raise ValueError('AuthorPlan witness has no unique actual draft')
        packet = drafts[0]['packet']
        source_pile = observed['actual_results'][0]['pile']
        execution_mode = 'NATIVE_AUTHORPLAN_COMPOSITION'
    elif identity.startswith('PIE_v2.0.Fin.tools.run_pie_assisted_plan_v0_1::CLI::') and workspace_root:
        returns = observed.get('actual_results') or []
        if len(returns) != 1 or returns[0].get('exit_code') != 0:
            raise ValueError('Planning CLI did not produce a successful return')
        returned = returns[0].get('output') or {}
        folder = _portable_member(workspace_root, returned['output'])
        receipt_file = folder / 'RECEIPT.json'
        if sha(receipt_file) != returned['receipt_sha256']:
            raise ValueError('Planning CLI receipt changed')
        receipt = json.loads(receipt_file.read_bytes())
        products = receipt['products']
        if len(products) != 2 or {r['path'] for r in products} != {'PLAN.md', 'context.json'}:
            raise ValueError('Unexpected planning CLI products')
        for row in products:
            if sha(_portable_member(folder, row['path'])) != row['sha256']:
                raise ValueError('Planning CLI product changed')
        packet = json.loads((folder / 'context.json').read_bytes())
        pile_ref = packet['derivation']['request']['pile_source']
        pile_path = _portable_member(workspace_root, pile_ref['path'])
        if sha(pile_path) != pile_ref['sha256']:
            raise ValueError('Planning source changed after generation')
        source_pile = json.loads(pile_path.read_bytes())
        execution_mode = 'DECLARED_CLI_SOURCE_DERIVATION_NOT_NATIVE_AUTHORPLAN_GATEWAY'
    else:
        raise ValueError('Unsupported planning executor witness')
    public_sources = [
        {'id': 'meowniverse', 'title': 'Meowniverse upstream project', 'url': 'https://github.com/akash098p/Meowniverse',
         'role': 'DONOR_REFERENCE_ONLY_NOT_BUNDLED', 'version': 'downloaded package reports 1.0.0; commit unknown'},
        {'id': 'generative_agents', 'title': 'Generative Agents: Interactive Simulacra of Human Behavior',
         'url': 'https://arxiv.org/abs/2304.03442v2', 'role': 'OPTIONAL_MEMORY_REFLECTION_RESEARCH_NOT_IMPLEMENTATION_PROOF'},
        {'id': 'voyager', 'title': 'Voyager: An Open-Ended Embodied Agent with Large Language Models',
         'url': 'https://arxiv.org/abs/2305.16291v2', 'role': 'OPTIONAL_SKILL_REUSE_RESEARCH_NOT_IMPLEMENTATION_PROOF'},
        {'id': 'user_design', 'title': 'User-authored PIE/CABBAGE pet-world and Trace Morph design',
         'url': None, 'role': 'UNPUBLISHED_USER_DESIGN_NOT_ATTRIBUTED_TO_A_PAPER'}]
    # Carry only the normalized demand, never original machine-bound ancestry.
    public_pile = {'schema': 'pie-example-constraint-record-v0.1', 'pile_id': source_pile['pile_id'],
                   'unknown': source_pile['unknown'], 'residents': source_pile['residents'],
                   'hyperedges': source_pile.get('hyperedges', []),
                   'scope': 'PORTABLE_DEMAND_PROJECTION_NOT_A_NEW_FACTORY_RECEIPT'}
    outline = [
        ('Recover the presentation seam', 'Inspect public Meowniverse event, rendering and save contracts; retain the shell, not an independent competing semantic update loop.', 'A versioned event/readout interface and an explicit missing-join list.'),
        ('Declare the pet world', 'Type care, time and wire events; define authoritative state, timing, units, event order and invalid-action behavior.', 'A domain packet and discriminating valid/invalid event cases.'),
        ('Construct the smallest adapter', 'Connect observation -> checked transition -> visible readout, preserving identities, authority and explicit loss/residue.', 'A checked construction and actual bounded execution, not just a proposal.'),
        ('Make care visible', 'A future feed/play/care action changes the pet and the readable world state; retain cause and consequence.', 'A player-visible local consequence plus its returned trace.'),
        ('Persist and recover', 'Record campaign state, actions, consequences and residue; save/reload and interrupt/reconnect the same construction.', 'Replay/recovery evidence, including stale or mismatched-state discrimination.'),
        ('Add Trace Morph', 'Map the user-designed wire graph to eight morphology coordinates; show unsupported connections as located open structure.', 'A witnessed transfer function, morph response and mismatch case.'),
        ('Crystallize evidence-bearing cards', 'Recognize only through a declared comparison face; retain player wiring, theory identity, ancestry and unresolved residue.', 'A versioned card; game recognition is not certification of a physical theory.'),
        ('Verify and review the experience', 'Compare with unchanged requirements, correct incident defects and reverify; evaluate accessibility, pacing, curiosity and fun with a human.', 'Scoped verification plus attributed player feedback; no invented satisfaction score.')]
    plan = {'schema': 'pie-public-assisted-plan-projection-v0.1', 'title': packet['title'],
            'intent': packet['intent'], 'summary': packet['summary'], 'user_inputs': packet['user_inputs'],
            'constraints': packet['constraints'],
            'declared_compositions': [{'operation_id': c['operation_id'], 'state': c['state'],
                                      'steps': c['step_ids']} for c in packet.get('candidate_fiber', [])],
            'implementation_outline': [{'id': 'P' + str(i+1), 'title': title, 'work': work, 'observable_return': output,
                                        'attribution': 'COORDINATOR_INTERPRETATION_NOT_EXECUTED_OR_COMPILER_DERIVED'}
                                       for i, (title, work, output) in enumerate(outline)],
            'comparison': {'status': packet.get('comparison', {}).get('status'),
                           'required_relation': packet.get('comparison', {}).get('required_relation')},
            'open_questions': packet.get('open_questions', []), 'sources': public_sources,
            'origin': {'operation': identity, 'execution_mode': execution_mode, 'execution_witness_sha256': witness_sha256,
                       'projection': 'Public role-preserving view; sender paths and raw source bindings intentionally not exported.'},
            'execution_authorized': False, 'human_acceptance': 'NOT_RECORDED'}
    request = dict(packet['derivation']['request'])
    request['pile_source'] = {'path': 'PIE_v2.0/plans/examples/tamagotchi-world/PILE_SPEC.json',
                             'sha256': hashlib.sha256((json.dumps(public_pile, indent=2, ensure_ascii=False)+'\n').encode()).hexdigest()}
    lines = ['# '+plan['title'], '', '> demo plan only; in this situation the user supplies local theory artifacts', '',
             '## The short request', '', *('> '+q['text'] for q in plan['user_inputs']), '',
             '## What this means', '', plan['summary'], '', '## Proposed implementation', '',
             'The outline below is the coordinating LLM’s attributed interpretation of the recovered design; it has not executed.', '']
    for item in plan['implementation_outline']:
        lines.extend(['### '+item['id']+' — '+item['title'], '', item['work'], '', 'Observable return: '+item['observable_return'], ''])
    lines.extend(['## Recovered constraints', ''])
    lines.extend('- '+c['text'] for c in plan['constraints'])
    lines.extend(['', '## What PIE actually generated', '',
                  'The source-derived planning helper recovered the demand relations and these declared candidate compositions: '+
                  ', '.join(c['operation_id'] for c in plan['declared_compositions'])+'.',
                  'Those declarations are not an implemented game adapter or an approved cross-operation sequence.',
                  'Actual entry point: '+execution_mode+'.',
                  'A domain typed comparison face remains '+str(plan['comparison']['status'])+'; missing bindings are construction work, not a claimed pass.', '',
                  '## Public sources and attribution', ''])
    lines.extend('- ['+s['title']+']('+s['url']+') — '+s['role'] if s['url'] else '- '+s['title']+' — '+s['role'] for s in public_sources)
    lines.extend(['', '## Still open', '', *('- '+q for q in plan['open_questions']), '',
                  'No human acceptance or execution authorization is inferred. Planned checks are not results.', ''])
    destination.mkdir(parents=True)
    (destination / 'PLAN.md').write_text('\n'.join(lines), encoding='utf-8')
    for name, value in [('PLAN.json', plan), ('SOURCES.json', public_sources), ('PILE_SPEC.json', public_pile), ('AUTHOR_REQUEST.json', request)]:
        write(destination / name, value)
    rows = [{'path': name, 'sha256': sha(destination / name)} for name in sorted(EXAMPLE_FILES)]
    write(destination / 'EXAMPLE_MANIFEST.json', {'schema': 'pie-public-plan-example-v0.1',
          'files': rows, 'origin_witness_sha256': witness_sha256, 'scope': 'PLAN_ONLY_NOT_GAME_OR_RELEASE_CERTIFICATION'})
    return {'example': str(destination), 'manifest_sha256': sha(destination / 'EXAMPLE_MANIFEST.json')}

DEPENDENCIES = ['transformers', 'peft', 'accelerate', 'safetensors', 'tokenizers',
                'numpy', 'mcp', 'z3-solver', 'tomli', 'six', 'nest_asyncio']
DOCS = ['PIE_INSTALL_INSTRUCTIONS_v0_1.md', 'PIE_FRESH_LLM_INSTRUCTIONS_v0_1.md', 'PIE_INITIAL_PROMPT_v0_1.md']
INSTALL_GUIDE = '''# Install PIE: Windows, Codex and OpenCode

This package supplies one executable/model payload, both native host adapters,
the current workflow skills, and a fresh working field. It does not copy the
sender's sessions, claims, credentials, environments or Serena index.
OpenModelica is optional. The example is a demo plan only; in this situation
the user supplies local theory artifacts. No Meowniverse code/assets are included.

## Before setup

Install Python 3.12 x64 (including the `py` launcher), uv/uvx, Codex and OpenCode.
The current OpenCode adapter targets the native @opencode/cli 2.x API, including
the desktop application's CLI, not a different similarly named package.
Keep the extracted release together, e.g. C:/PIE. Network access is required to
install pinned Python dependencies, CPU Torch and Serena 1.7.0. This is not an
offline Python-environment image. Extra domain tools are not silently installed:
paper authoring requires orx and a working LaTeX toolchain; their live workflow
qualification remains in RELEASE_ACCEPTANCE.json. Linux is not qualified.

## Verify and configure

Check the ZIP's SHA-256 against its .zip.sha256 sidecar before extracting it.
Open PowerShell in the extracted directory containing setup.py:

```powershell
py -3.12 ./setup.py verify
py -3.12 ./setup.py configure --workers 3
```

Configure installs dependencies, binds the actual receiver paths and generates
workspace/PIE_v1.0 if it is absent. It does not start services, grant hook trust,
create agent sessions or register either app. To inspect the workspace before
dependency installation, run `py -3.12 ./setup.py workspace --workers 3` BEFORE
configure; do not run workspace again after configure has already created it.
Existing workspaces are never overwritten or merged. For another field use
--repository-root with its PIE_v1.0 directory. A preexisting field must contain
PIE_v2.0. Optional --reuse-python and --serena bind already installed dependencies.
Reconfiguration needs a fresh extraction, not overwriting a live installation.

No particular user name, drive, extraction directory or development checkout is
required. For example, to use separate paths (including spaces):

```powershell
py -3.12 ./setup.py configure --repository-root "D:/Research/My field" --data-root "D:/PIE data"
```

The field's name is your choice; its internal layout contains PIE_v2.0.
Configure writes receiver-local Python, plugin, data and field bindings. Keep the
extracted payload in place after configuration. To move it, extract and configure
a fresh copy. Historical research locators retain their provenance; they are not
installation prerequisites. A browser tunnel is optional and requires your own
tunnel identity and credentials; the author's connection is never distributed.

Agent delegation and model-worker invocation require an explicit user request.
Installing PIE or reading an example does not authorize either.

The generated field contains WORKSPACE.json, AGENTS.md, an architecture snapshot,
the populated demo plan, onboarding prompts and empty coordination directories.
It is not a full copy of the development repository. Runtime sources/models stay
in plugin/runtime; the runtime_source_index locates them without granting edit
authority or pretending a writable field counterpart exists.

## Start and install the native hosts

```powershell
py -3.12 ./setup.py start
py -3.12 ./setup.py register
```

Register adds the Codex marketplace. In Codex, install PIE Host Runtime from
PIE Transfer, approve its requested hook trust, and restart the app. Keep the
extracted release: receiver bindings refer to its payload and workspace.

Configure also prepares hosts/opencode/opencode.binding.json and
OPENCODE_CONFIG_ADDITIONS.json. Merge the latter's `plugins` entry into your
native OpenCode config (normally ~/.config/opencode/opencode.jsonc). Preserve
existing plugins/settings/secrets; do not replace your entire config with this
fragment. It names hosts/opencode/index.ts in THIS extraction, not a sender
cache, external MCP proxy or repository development path. Restart OpenCode.
Its native adapter registers the eight skills, PIE tools, both solvers and the
same explicitly bound HTTP Serena endpoint. Native registration still requires
an actual app reload check; writing the fragment is not that check.

Open workspace/PIE_v1.0 as the project in both apps so AGENTS.md and WORKSPACE.json
are visible. Codex orchestrates; OpenCode workers receive bounded assignments.
The onboarding prompts are under PIE_v2.0/onboarding. Worker count describes
roles/directories, not pre-created chats or autonomous background workers.

## Ownership and file locations

- Codex backend: 127.0.0.1:27632, receiver-data/codex (dedicated history).
- OpenCode backend: 127.0.0.1:27631, receiver-data/opencode (dedicated history).
- Serena: one guarded receiver-owned HTTP server, 127.0.0.1:9121/mcp.
- One shared installed code/model payload; no duplicate Qwen weights per worker.
- Field roots: plans, projects, evidence, runs, exchange, claims and inbox are
  explicitly recorded in WORKSPACE.json. Shared Qwen ownership uses the exchange
  lease; a worker must not steal another owner's lease or start its own model tree.

Later Codex session-starts use the receiver startup helper. The OpenCode native
adapter can request the same receiver Serena guard even when OpenCode opens
first. This is one ownership mechanism, not another stdio Serena. Occupied ports
with unmatched ownership are refused, not killed. Inspect the receiver logs;
never cure a connection miss by launching another singleton.

Generated-workspace CLI calls use the field as cwd and receive PIE_REPOSITORY_ROOT,
PIE_WORKSPACE_ROOT and PIE_PLANS/PROJECTS/EVIDENCE/RUNS/EXCHANGE/CLAIMS/INBOX_ROOT.
Explicit argv is preserved. Legacy scripts with source-relative or hard-coded
paths still require an explicit supported adapter/output argument; these are not
silently rewritten. Backend receipts and ENGINE heads remain host-local state,
not research outputs to copy into claims/inbox.

## Check real operation

In each restarted app, call pie_status and inspect its field/runtime/run-root
bindings. Confirm different backend ports/history and the intended shared code.
Call Serena initial_instructions then one exact cone-provided symbol query on
PIE_v1.0. Confirm all eight workflow skills and the separate system/domain solver
tools are visible. Native API connection is not proved by matching file hashes.

Read the demo PLAN.md under PIE_v2.0/plans/examples/tamagotchi-world, then use
pie-plan to create/save/reload a separate plan from your own artifacts. A plan
draft is not human acceptance or a build. For staged implementation, recover
lineage, use pie_plan_update and ENGINE, execute the bound work, and return its
actual consequence through its own live handles. Never borrow an expired cell.

Run one delegated sealed exchange, one supported Qwen construction/actual return,
and a restart recovery check before claiming the complete installed workflow.
RELEASE_ACCEPTANCE.json distinguishes measured scopes from unrun cases. Historical
receipts and synthetic source tests are not fresh-PC results or general scientific
validation. Declining OpenModelica must not disable any non-Modelica path.
'''
ENGINE_MODEL_PROTOTYPE_NOTE = 'PIE_ENGINE_MODEL_PROTOTYPE_BUILDING_v0_1.md'
ENGINE_MODEL_PROTOTYPE_TEXT = r'''# ENGINE and update path for model and prototype building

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
'''
EVIDENCE = ['runs/pie_all_tools_cold_proof_v0_1.json',
            'piles/same_same_coordinate_grid_v0_1/ALL_TOOLS_EXPOSURE_UPDATE_v0_1.json']


def synchronize_skills(source_v2: Path, root: Path, installed_bundle: Path | None = None) -> dict:
    """Two native loaders, one byte-identical skill set with source lineage."""
    source_root = (installed_bundle / 'skills' if installed_bundle else
                   source_v2 / 'Fin/opencode_plugin_pie_host_v0_1/skills')
    plugin = root / 'plugin'
    manifest_path = plugin / 'BUNDLE_MANIFEST.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    rows = {row['path']: row for row in manifest['files']}
    checked = []
    names = sorted(p.name for p in source_root.iterdir() if (p / 'SKILL.md').is_file()) if installed_bundle else WORKFLOW_SKILLS
    for name in names:
        source = source_root / name / 'SKILL.md'
        data = source.read_bytes()
        if not re.search(r'(?m)^name: ' + re.escape(name) + r'\s*$', data.decode('utf-8')):
            raise ValueError('Skill identity does not match its directory: ' + name)
        body = data.decode('utf-8').replace('# PIE Host Runtime (OpenCode)', '# PIE Host Runtime')
        if name == 'pie-plan' and not installed_bundle:
            body += '\n\nFor assisted document planning recover `AuthorPlan` and fill its declared form. '
            body += 'The native composition recovers inputs then derives a source-shaped draft; '
            body += 'save/load is separate. Missing pile-plan common-face bindings remain open, '
            body += 'not predicates invented from prose or an assertion of human acceptance.\n'
        data = (body.rstrip() + ('' if '## Receiver workspace binding' in body else RECEIVER_SKILL_NOTE)).encode('utf-8')
        relative = 'skills/' + name + '/SKILL.md'
        for target in (plugin / relative, root / 'hosts/opencode' / relative):
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        rows[relative] = {'path': relative, 'role': 'shared-native-workflow-skill',
            'source': str(source.resolve()), 'source_sha256': sha(source),
            'sha256': sha(plugin / relative), 'packaging_transform': 'shared-host-title-and-receiver-root-guidance'}
        checked.append({'name': name, 'sha256': sha(plugin / relative), 'source_sha256': sha(source)})
    manifest['files'] = [rows[key] for key in sorted(rows)]
    write(manifest_path, manifest)
    return {'skills': checked, 'same_content_both_hosts': True}


def copy_installed_bundle(source: Path, destination: Path) -> dict:
    """Export only the hash-verified installed closure, never host data/caches."""
    source = source.resolve()
    manifest = json.loads((source / 'BUNDLE_MANIFEST.json').read_text(encoding='utf-8'))
    if hashlib.sha256(canonical(manifest['files'])).hexdigest() != manifest['content_set_sha256']:
        raise ValueError('Installed bundle manifest digest mismatch')
    rows, recovered = [], []
    for row in manifest['files']:
        member = _portable_member(source, row['path'])
        if not member.is_file() or sha(member) != row['sha256']:
            # Some callable historical compilers rewrite their own ancestry
            # artifact. Recover the sealed bytes, never bless the changed hash.
            original = Path(row.get('source') or '')
            if not original.is_file() or sha(original) != row['sha256']:
                raise ValueError('Installed bundle member missing or stale: ' + row['path'])
            recovered.append({'path': row['path'], 'sha256': row['sha256'],
                              'observed_installed_sha256': sha(member) if member.is_file() else None,
                              'disposition': 'SEALED_MEMBER_RECOVERED_FROM_HASH_MATCHING_SOURCE'})
            member = original
        target = _portable_member(destination, row['path'])
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(member, target)
        rows.append({'path': row['path'], 'sha256': row['sha256'],
                     'role': row.get('role', 'installed-runtime-member')})
    # Absolute sender source/backup locators are ancestry, not receiver bindings.
    exported = {'schema': manifest['schema'], 'files': sorted(rows, key=lambda r: r['path']),
                'installed_parent_content_set_sha256': manifest['content_set_sha256'],
                'mutable_state_copied': False,
                'native_capabilities': manifest.get('native_capabilities', {})}
    exported['content_set_sha256'] = hashlib.sha256(canonical(exported['files'])).hexdigest()
    write(destination / 'BUNDLE_MANIFEST.json', exported)
    return {'content_set_sha256': exported['content_set_sha256'],
            'installed_parent_content_set_sha256': manifest['content_set_sha256'],
            'members': len(rows), 'source': 'HASH_VERIFIED_INSTALLED_PAYLOAD',
            'recovered_members': recovered}


def assemble(source_v2: Path, root: Path, python: Path, version: str, example_source: Path | None = None,
             installed_bundle: Path | None = None) -> dict:
    source_v2, root = source_v2.resolve(), root.resolve()
    if root.exists():
        raise ValueError('Use a new release directory; existing releases are never overwritten')
    if root == source_v2 or root in source_v2.parents:
        raise ValueError('Release must not replace the source workspace')
    example_source = example_source or source_v2 / 'runs/release_example_workspace_v0_1/example_v0_2'
    if not (example_source / 'EXAMPLE_MANIFEST.json').is_file():
        raise ValueError('Generate the populated plan-only example before assembling a transfer')
    validate_example(example_source)
    root.mkdir(parents=True)
    plugin = root / 'plugin'
    built = (copy_installed_bundle(installed_bundle, plugin) if installed_bundle else
             build(source_v2, plugin, python))
    # Release helpers are current packaging source, not historical installed copies.
    for name in ('build_transfer_package_v0_1.py', 'receiver_setup_v0_1.py', 'build_plugin_bundle_v0_1.py', 'release_dependencies_v0_1.py'):
        shutil.copy2(Path(__file__).with_name(name), plugin / 'tools' / name)
    manifest_path = plugin / '.codex-plugin/plugin.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    manifest['version'] = version
    write(manifest_path, manifest)
    # Distribution-local bindings, not sender paths. setup.py fills them in.
    write(plugin / 'runtime.local.json', {'schema': 'pie-local-dependency-binding-v0.1',
          'python': None, 'repository_root': None, 'receiver_setup_required': True})
    runtime_v2 = plugin / 'runtime/PIE_v1.0/PIE_v2.0'
    write(runtime_v2 / 'Fin/codex_plugin_pie_host_v0_1/.mcp.json',
          {'mcpServers': {'pie-plugin-solver': {'command': 'python'}}})
    config = json.loads((plugin / '.mcp.json').read_text(encoding='utf-8'))
    for server in config['mcpServers'].values():
        server['command'] = 'python'
        server.pop('env', None)
    domain = json.loads(json.dumps(config['mcpServers']['pie-plugin-solver']))
    domain['args'] = ['./mcp_proxy/pie_domain_solver_v0_1.py']
    config['mcpServers']['pie-solver'] = domain
    config['mcpServers']['serena'] = {'url': 'http://127.0.0.1:9121/mcp', 'startup_timeout_sec': 180, 'tool_timeout_sec': 120}
    write(plugin / '.mcp.json', config)
    hooks = json.loads((plugin / 'hooks/hooks.json').read_text(encoding='utf-8'))
    hooks['hooks']['SessionStart'][0]['hooks'] = [{
        'type': 'command', 'command': 'python "${PLUGIN_ROOT}/tools/receiver_setup_v0_1.py" session-start',
        'statusMessage': 'Connecting the receiver-owned PIE backend and shared HTTP Serena', 'timeout': 400}]
    write(plugin / 'hooks/hooks.json', hooks)
    reseal(plugin, built['content_set_sha256'])

    # The installer creates a fresh thin field. Runtime/model closure stays in
    # the executable payload; no sender claims, state, downloads or campaigns.
    example = attach_example(example_source, root)
    prepare_workspace_template(source_v2, root, example)
    initialize_acceptance(root)
    # Native OpenCode adapter source is distinct from the Codex MCP gateway.
    # Do not copy its development machine's opencode.binding.json.
    native_source = source_v2 / 'Fin/opencode_plugin_pie_host_v0_1'
    for folder in ('src', 'skills'):
        for path, relative in files(native_source / folder):
            target = root / 'hosts/opencode' / folder / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    for name in ('index.ts', 'package.json', 'README.md'):
        shutil.copy2(native_source / name, root / 'hosts/opencode' / name)
    write(root / 'hosts/opencode/opencode.binding.json', {
        'schema': 'pie-opencode-local-binding-v0.1', 'receiver_setup_required': True,
        'bundle_root': None, 'python': None, 'repository_root': None, 'data_root': None,
        'register_solvers': True, 'backend': {'host': '127.0.0.1', 'port': 27631}})
    skill_set = synchronize_skills(source_v2, root, installed_bundle)
    reseal(plugin, built['content_set_sha256'])
    for name in DOCS + EVIDENCE:
        source = source_v2 / name
        target = root / 'historical-reference' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    for name in DOCS:
        if name != 'PIE_INSTALL_INSTRUCTIONS_v0_1.md':
            shutil.copy2(source_v2 / name, root / name)
    (root / 'PIE_INSTALL_INSTRUCTIONS_v0_2.md').write_text(INSTALL_GUIDE, encoding='utf-8')
    (root / 'START_HERE.md').write_text('# PIE distribution\n\nRead [installation instructions](PIE_INSTALL_INSTRUCTIONS_v0_2.md).\n'
        'See RELEASE_ACCEPTANCE.json for tested and still-open scopes.\n', encoding='utf-8')
    for destination in (root / ENGINE_MODEL_PROTOTYPE_NOTE,
                        root / 'historical-reference' / ENGINE_MODEL_PROTOTYPE_NOTE):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(ENGINE_MODEL_PROTOTYPE_TEXT, encoding='utf-8')
    shutil.copy2(Path(__file__).with_name('receiver_setup_v0_1.py'), root / 'setup.py')
    lock = {name: importlib.metadata.version(name) for name in DEPENDENCIES}
    (root / 'requirements-runtime.txt').write_text('\n'.join(f'{name}=={v}' for name, v in lock.items()) + '\n', encoding='utf-8')
    write(root / 'DEPENDENCY_PROVENANCE.json', {'recorded_sender_versions': {**lock, 'torch': importlib.metadata.version('torch')},
         'receiver_torch': '2.6.0 CPU, from https://download.pytorch.org/whl/cpu', 'serena': 'serena-agent==1.7.0',
         'python': '3.12 recommended; explicit existing runtime may be supplied', 'third_party_binaries_copied': False})
    write(root / '.agents/plugins/marketplace.json', {'name': 'pie-transfer', 'interface': {'displayName': 'PIE Transfer'},
         'plugins': [{'name': 'pie-host-runtime', 'source': {'source': 'local', 'path': './plugin'},
                      'policy': {'installation': 'AVAILABLE', 'authentication': 'ON_INSTALL'}, 'category': 'Developer Tools'}]})
    proof = json.loads((source_v2 / EVIDENCE[0]).read_text(encoding='utf-8'))
    write(root / 'CALIBRATION_EVIDENCE_INDEX.json', {
        'schema': 'pie-transfer-calibration-evidence-v0.1',
        'historical_sources': [{'path': 'historical-reference/' + name, 'sha256': sha(source_v2 / name)} for name in EVIDENCE],
        'historical_checks': proof.get('checks'),
        'historical_fixture_disposition': proof.get('fixture_disposition'),
        'recovery_boundary': 'The historical proof retains embedded returns. Deleted temporary fixture files are not recreated, relabeled or aliased. Follow the embedded pile_actual_return.output and factory_return records; retain missing external ancestry as residue.',
        'new_receiver_proof': 'Run the supplied initial prompt after installation. Historical proof is not acceptance of this receiver.',
        'mutable_sender_state_copied': False})
    recovery = []
    for relative in MODEL_PROTOTYPE_RECOVERY_ARTIFACTS:
        source = source_v2 / relative
        recovery.append({'path': relative, 'sha256': sha(source),
            'plugin_path': 'plugin/runtime/PIE_v1.0/PIE_v2.0/' + relative,
            'workspace_path': None})
    write(root / 'MODEL_PROTOTYPE_RECOVERY_INDEX.json', {
        'schema': 'pie-model-prototype-recovery-index-v0.1',
        'artifacts': recovery,
        'authority': 'RECOVERY_LINEAGE_ONLY_NOT_ACTIVATION_OR_PROMOTION',
        'recovery_law': 'Recover only when retained bytes match the recorded SHA-256; otherwise carry a lineage mismatch.'})
    receipt = {'schema': 'pie-windows-transfer-v0.1', 'version': version, 'base_bundle': built,
               'field_weight_files_excluded': True, 'sender_services_changed': False,
               'solver_roles': {'pie-plugin-solver': 'ZP system reference', 'pie-solver': 'ZS mutable domain; 50-item parent'},
               'serena': 'persistent receiver-owned streamable-http; no stdio startup',
               'example': example, 'workspace': 'INSTALLER_GENERATED_FROM_WORKSPACE_TEMPLATE',
               'shared_skills': skill_set,
               'release_certified': False,
               'later_residue': ['simultaneous Codex/Claude operation on one PC', 'receiver clean-PC dependency installation and app hook trust']}
    from release_dependencies_v0_1 import attach
    attach(root, Path(__file__).resolve().parents[1] / 'LICENSE')
    reseal(plugin, built['content_set_sha256'])
    receipt['license'] = 'MIT'
    receipt['dependency_inventory'] = 'DEPENDENCIES.json'
    write(root / 'TRANSFER_BUILD_RECEIPT.json', receipt)
    return receipt


def seal(root: Path) -> dict:
    entries = [{'path': rel.as_posix(), 'sha256': sha(path), 'size': path.stat().st_size}
               for path, rel in files(root) if rel.as_posix() != 'TRANSFER_MANIFEST.json']
    write(root / 'TRANSFER_MANIFEST.json', {'schema': 'pie-transfer-file-set-v0.1', 'files': entries,
          'content_set_sha256': hashlib.sha256(canonical(entries)).hexdigest()})
    return {'files': len(entries), 'uncompressed_bytes': sum(row['size'] for row in entries)}


def refresh_helpers(root: Path, source_v2: Path) -> None:
    """Refresh generated, unreleased helper copies after an observed test repair."""
    if root.with_suffix('.zip').exists() or (root / 'RECEIVER_SETUP_RECEIPT.json').exists():
        raise ValueError('Never rewrite a released or receiver-configured package')
    if (root / 'WORKSPACE_TEMPLATE.json').exists():
        raise ValueError('Rebuild a new generated-workspace candidate; do not mutate its bound template')
    plugin = root / 'plugin'
    current = source_v2 / 'Fin/codex_plugin_pie_host_v0_1'
    names = ['tools/build_plugin_bundle_v0_1.py', 'tools/build_transfer_package_v0_1.py',
             'tools/receiver_setup_v0_1.py', 'mcp_proxy/pie_domain_solver_v0_1.py',
             'hooks/receiver_serena_v0_1.ps1', 'tests/test_transfer_package_v0_1.py']
    for name in names:
        shutil.copy2(current / name, plugin / name)
    shutil.copy2(current / 'tools/receiver_setup_v0_1.py', root / 'setup.py')
    for name in DOCS:
        shutil.copy2(source_v2 / name, root / name)
        shutil.copy2(source_v2 / name, root / 'workspace/PIE_v1.0/PIE_v2.0' / name)
    for destination in (root / ENGINE_MODEL_PROTOTYPE_NOTE,
                        root / 'workspace/PIE_v1.0/PIE_v2.0' / ENGINE_MODEL_PROTOTYPE_NOTE):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(ENGINE_MODEL_PROTOTYPE_TEXT, encoding='utf-8')
    manifest = json.loads((plugin / 'BUNDLE_MANIFEST.json').read_text())
    for row in manifest['files']:
        if row['path'] in names:
            row['post_test_source_sha256'] = sha(current / row['path'])
    write(plugin / 'BUNDLE_MANIFEST.json', manifest)
    reseal(plugin, manifest['content_set_sha256'])
    seal(root)


def archive(root: Path, output: Path) -> dict:
    if output.exists():
        raise ValueError('Archive already exists; use a new version')
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as z:
        for path, relative in files(root):
            z.write(path, root.name + '/' + relative.as_posix())
    result = {'archive': str(output), 'bytes': output.stat().st_size, 'sha256': sha(output)}
    output.with_suffix(output.suffix + '.sha256').write_text(result['sha256'] + '  ' + output.name + '\n', encoding='ascii')
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-v2', type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--version', default='0.1.0+transfer.20261011')
    parser.add_argument('--installed-bundle', type=Path, help='Export the verified current installed payload instead of rebuilding an older source inventory')
    parser.add_argument('--example-source', type=Path, help='Generated plan-only example package')
    parser.add_argument('--export-author-witness', type=Path, help='Export a witnessed source-derived planning draft, without assembling a transfer')
    parser.add_argument('--witness-sha256')
    parser.add_argument('--workspace-root', type=Path)
    parser.add_argument('--archive-only', action='store_true')
    parser.add_argument('--assemble-only', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    if args.export_author_witness:
        if not args.witness_sha256:
            parser.error('--witness-sha256 is required for export')
        print(json.dumps(export_plan_example(args.export_author_witness, args.witness_sha256, root,
                                           workspace_root=args.workspace_root)))
        return
    if not args.archive_only:
        print(json.dumps(assemble(args.source_v2, root, Path(sys.executable), args.version, args.example_source,
                                  args.installed_bundle)))
    if not args.assemble_only:
        sealed = seal(root)
        print(json.dumps({**sealed, **archive(root, root.with_suffix('.zip'))}))


if __name__ == '__main__':
    main()
