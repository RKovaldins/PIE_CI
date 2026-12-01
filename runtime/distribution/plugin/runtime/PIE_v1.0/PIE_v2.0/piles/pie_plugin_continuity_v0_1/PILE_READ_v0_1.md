# PIE Plugin Continuity Pile — Read Face

This pile does not upgrade the plugin. It specifies the organism the plugin
must eventually carry:

\[
PIEHostOS_t
=
(K_t,\mathcal O_t,\mathcal T_t,\mathcal A_t,B_t,\Xi_t;E_t,\rho_t).
\]

The operating-system intersection is structural.  \(K_t\) is the kernel and
trusted base; \(\mathcal O_t\) the operator/system-call ABI;
\(\mathcal T_t\) executable services and drivers; \(\mathcal A_t\) the
scheduler, process/service manager, I/O completion path, and update
coordinator; \(B_t\) the BRAIN; and \(\Xi_t\) the filesystem, transaction
journal, registry, event
log, and recovery state.  An active PIE cell is a bounded process/job object.
Codex is a replaceable user-space integration process, not continuity
authority.

The BRAIN is not a rename that erases the prison array:

\[
B_t=(Q_t,W_t,Z^P_t,Z^S_t,S^{code}_t,S^{language}_t;\mu_t).
\]

The prison array \(Q_t\) is its generative component.  The warden \(W_t\),
PIEplugin model \(Z^P_t\), PIEsolver model \(Z^S_t\), current Serena code
surface, future Serena document/language surface, and typed memory interface
are distinct components with distinct authorities.

The pile contains two different planned updates:

\[
\Delta B_t=\text{complete and synchronize the BRAIN models},
\qquad
\Delta\mathcal A_t=\text{schedule and commit their lawful use}.
\]

They meet through a typed command/result interface; neither object contains the
other.  The orchestration update is

\[
\begin{aligned}
Freeze(K^\star,\mathcal O^\star,\Sigma^\star)
&\to Begin_{\Xi}(\tau)
\to MutateLive(Z^S_t)\\
&\to Compile(Z^P_t)
\to SolveBoth
\to Verify_{\chi_{PS}}
\to Return\\
&\to (Promote\ \underline\lor\ CarryResidue)
\to Commit_{\Xi}(\tau).
\end{aligned}
\]

Thus “the live solver was not mutated” is not a successful safety condition.
The live mutation is the working candidate.  Safety is parent recovery plus
two independently compiled, current-anchor-bound Z3 projections that agree on
their typed observables and receive a recorded update decision.  The Z3
projections belong to BRAIN; the mutation/solve/return/decision sequence belongs
to orchestration.

In the concrete Windows projection, those seats correspond to the NT
kernel/executive, Native API, services/executables/drivers, scheduler plus
Process Manager/Service Control Manager/I/O Manager, AppContainer- or
Job-Object-like generative processes, the Security Reference Monitor, and
NTFS/Registry/Event Log/journal/restart state.

The load-bearing dependency is

\[
\Xi_t
\longrightarrow
C_{\Xi}(\tau)
\longrightarrow
LawfulDispatch_{\mathcal A}(\tau).
\]

Storage realizes continuity.  Continuity constrains orchestration:

\[
\begin{aligned}
LawfulDispatch_{\mathcal A}(\tau)
\iff{}&
Begin_{\Xi}(\tau,parent,request)
\prec Dispatch_{\mathcal A}(\tau)\\
&\prec WorldReturn(\tau)
\prec Commit_{\Xi}(\tau,result,residue,close,child)\\
&\land Recover_{\Xi}(parent)
\land Recover_{\Xi}(successor).
\end{aligned}
\]

The earlier `Sync` name is retained only as a compatibility alias:

\[
Sync(\tau):=CoherentCommit_{\Xi}(\tau).
\]

This is transactional coherence, not clock or lockstep synchronization.

The current plugins expose two real breaks:

\[
\mathrm{Serena}
\xrightarrow{\text{Codex paraphrase}}
\mathrm{MCP\!\!-\!Solver}
\xrightarrow{\text{Codex restatement}}
\mathrm{PIEHost},
\]

and

\[
\mathcal A_t\oplus\Xi_t
\not\Rightarrow
RecoverableProcessLifecycle.
\]

The constituent inventory registered 273 seat memberships over 271 distinct
paths.  The first-order solver model is satisfiable and now specifies the
write-ahead lifecycle, but it does not claim that the runtime implements it:

\[
\begin{gathered}
SpecificationSeated_1=1,
\qquad TypedTransport=0,\\
WriteAheadLifecycleSpecified=1,
\qquad RecoverableLifecycleImplemented=0,\\
SixSeatCoherentCommit=0,
\qquad TerminalClose=0.
\end{gathered}
\]

Ratio Construendi classified the original transport obstruction as
`missing_interpretation_bridge` and selected
`Gamma::bridge_recovery`.  The operating-system intersection adds the direct
orchestration/storage obligation that co-presence alone could not express.

The result remains a frozen first-order comparison surface:

\[
\text{specified lifecycle}\neq\text{implemented lifecycle}.
\]

The pile now also carries an append-only replay index for every solver revision
observed in the current history:

\[
\begin{array}{c|c|c}
revision & model\ evidence & replay\ payload\\
\hline
0 & bootstrap\ digest & protected\ bootstrap\ reference\\
1 & event+digest & unavailable\\
2 & event+digest & full\ item\text{-}50\ body\\
3 & event+digest & full\ item\text{-}50\ body
\end{array}
\]

Revisions 2 and 3 are stored under `solver_replays/`; revision 1 is recorded as
digest-only rather than reconstructed from invented content.  This closes the
immediately recoverable historical gap but does not yet automate capture on
future `add_item`, `replace_item`, or `delete_item` operations.

Current state: `FIRST_ORDER_SPECIFICATION_SEATED_CORE_UPDATE_OPEN`.

The current PIEsolver process has now been mutated rather than protected from
mutation.  Item 50 is active at live-process revision 3, digest
`4db7ff136981232ab3a3a12f8c64d62112d7c5c382f04dbbf787dfbc14b307f0`,
and solves SAT.  Its relevant readout is

\[
\begin{gathered}
LiveSolverCandidate=1,\qquad Entered_{\mathcal U}=1,\\
DualZ3SyncRequired=1,\qquad BrainModelGate=0,\\
OrchestrationUpdateSpecified=1,\qquad InterfaceTyped=1,\\
CurrentAnchorBinding=0,\qquad OrchestrationUpdateCertified=0,\\
TerminalClose=0.
\end{gathered}
\]

The earlier revision table belongs to the prior solver-process history.  The
revision numbers are process-local; they must not be falsely merged with this
new process-local revision merely because the integers coincide.

Unexecuted second-order children:

1. rebase PIEsolver's older projection to the newest core/operators and the finished pile;
2. implement the independent PIEplugin Z3 projection;
3. verify the two projections through \(\chi_{PS}\);
4. typed Serena → PIEsolver → PIE Host transport;
5. storage-backed recoverable process lifecycle;
6. transactionally coherent six-seat return;
7. only afterward, the solver-model ↔ prison-array ↔ Serena document/language three-way intersection.

The stored item-50 delta is a replayable candidate input to that later pass;
it is not an activated successor bootstrap and does not itself decide
promotion.

## Ingested LANGUAGE constituent and conjugacy pattern

`serena_nl_translation_v0_1` is now an exact constituent of this pile, not a
parallel destination pile. Its four files are content-addressed in the pile
specification and constituent ledger.

The tested face is narrow and real:

\[
N:\mathrm{word}^{\star}\to\mathbb N
\]

is invariant across the tested number grammars, while their composition rules
and carried \(I_X\) residue differ. The arbitrary-document invariant remains
open.

Conjugacy is now a planning and specification pattern:

\[
\Sigma^+=\text{required structure},
\qquad
\Sigma^-=\text{forbidden structure},
\]

\[
J_H^2=1,
\qquad H\circ J_H=H.
\]

For the projector complement \(Q=1-\Pi\), conjugation swaps
\(\Pi X\Pi\leftrightarrow QXQ\), while \(X\) and
\(I_X=\Pi XQ+QX\Pi\) remain fixed. The invariant chooses the targeted
inversion. If it does not select one conjugate, the OR is carried rather than
filled by free negation.

This updates the two planned objects without merging them: BRAIN constructs and
checks the positive/negative model pair; orchestration schedules only the
targeted mutation returned by that model and records its consequence.
