# Theorem — First-Order Specification Before Second-Order Realization

## Statement

Let the development organism at time \(t\) be

\[
\mathcal P_t=(K_t,\mathcal O_t,\mathcal T_t,\mathcal A_t,B_t,\Xi_t;E_t,\rho_t),
\]

where \(K_t\) is the core, \(\mathcal O_t\) the operators,
\(\mathcal T_t\) the tools, \(\mathcal A_t\) the orchestration,
\(B_t\) the BRAIN, and \(\Xi_t\) receipt and lineage storage.  The prison
array is retained as one BRAIN component rather than inflated into the whole:

\[
B_t=(Q_t,W_t,Z^P_t,Z^S_t,S^{code}_t,S^{language}_t;\mu_t).
\]

Here \(Q_t\) is the dual-Qwen prison array, \(W_t\) the deterministic warden,
\(Z^P_t\) the PIEplugin Z3 projection, \(Z^S_t\) the PIEsolver Z3 projection,
\(S^{code}_t\) the present Serena code/symbol surface,
\(S^{language}_t\) the future document and natural-language translation
surface, and \(\mu_t\) the typed interface from BRAIN into \(\Xi_t\).

Let \(D_{\mathcal P}\) be a first-order dry-run operator over a proposed event
trace \(\Gamma\):

\[
D_{\mathcal P}(\Gamma)
=
(\widehat{\mathcal P}_{t+1},\widehat\Xi_{t+1},\rho_D),
\qquad
\Delta_{\mathrm{implementation}}=0.
\]

The hat marks predicted state. The dry run may evaluate what an equation,
script, route, or component *would* do, but it may not count that prediction as
an implemented capability.

For a Ratio Construendi pile \(\mathfrak P\), define

\[
K(\mathfrak P)=\bigcap_{c\in V(\mathfrak P)}\operatorname{Sat}(c)
\]

and recover the minimal sufficient basis

\[
\mathcal B^\star
=
\arg\min_{\mathfrak P'\subseteq\mathfrak P}
\left\{|\mathfrak P'|:K(\mathfrak P')=K(\mathfrak P)\right\}.
\]

The first-order specification is

\[
\boxed{
\Sigma^\star
=
\operatorname{Freeze}
\circ\operatorname{CompileSpec}
\circ\operatorname{RecoverMinimalBasis}
\circ D_{\mathcal P}(\Gamma).
}
\]

Then a second-order realization is admissible only after \(\Sigma^\star\) is
frozen and only as a new pass:

\[
\operatorname{Admit}(R_2)
\Longrightarrow
\operatorname{Frozen}(\Sigma^\star)
\land
\neg\operatorname{SimulationClaimedAsExecution}.
\]

## Useful-data update and recoverable-commit law

For admitted datum \(d\), compare the Ratio Construendi construction face with
and without that datum:

\[
C_t(d)=RatioConstruendi(K_t\oplus d),
\qquad
C_t(\varnothing)=RatioConstruendi(K_t),
\]

where

\[
C_t=(F_t,\mathcal B_t^\star,\widehat x_t,\rho_t)
\]

contains the survivor fiber, minimal sufficient basis, bound operational
witness, and carried residue. Define

\[
\Delta_C(d)
=
\mathbf 1\!\left[C_t(d)\not\equiv C_t(\varnothing)\right].
\]

Data is useful only when it has been explicitly returned as update pressure,
has bound provenance, and changes this construction face:

\[
\boxed{
Useful(d\mid K_t)
\iff
ReturnedPressure(d)\land ProvenanceBound(d)\land \Delta_C(d).
}
\]

Let \(u_t\) be the corresponding core-update need. The trigger is biconditional:

\[
\boxed{u_t\iff Useful(d\mid K_t).}
\]

Useful data must enter the existing PIE update operator

\[
\mathcal U
=
Return\circ CarryResidue\circ Provenance\circ Compile\circ Compose
\circ Recover\circ Sort_2\circ Generate.
\]

Its decision is typed:

\[
d_t=1
\Longrightarrow
Enter_{\mathcal U}(\Sigma^\star)
\Longrightarrow
\bigl(Promote(K_{t+1})\ \lor\ CarryResidue(\rho_{t+1})\bigr),
\]

and exactly one terminal face is allowed.  Before that decision, neither
candidate disappearance nor terminal closure is lawful.

Storage does not merely retain evidence after orchestration.  It realizes the
temporal continuity against which orchestration is lawful.  Define

\[
C_{\Xi}(\tau)
:=
Recover_{\Xi}
(parent,proposal,route,action,consequence,residue,close,child)_{\tau}.
\]

The orchestration/storage edge is a write-ahead recoverable lifecycle:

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

Thus storage realizes continuity and continuity constrains orchestration:

\[
\Xi_t\models C_{\Xi}(\tau),
\qquad
C_{\Xi}(\tau)\models LawfulDispatch_{\mathcal A}(\tau).
\]

For the six seats

\[
\mathbb S=\{K,\mathcal O,\mathcal T,\mathcal A,B,\Xi\},
\]

one update transaction \(\tau\) is transactionally coherent iff

\[
CoherentCommit_{\Xi}(\tau)
\iff
LawfulDispatch_{\mathcal A}(\tau)
\land
\bigwedge_{X\in\mathbb S}
\left[
Txn(X_{t+1})=\tau
\land
\Pi_X X_{t+1}=X_t
\right].
\]

For compatibility with the earlier solver variable,

\[
Sync(\tau):=CoherentCommit_{\Xi}(\tau).
\]

This is not clock or lockstep synchronization.  For an unchanged seat,
\(\Pi_X\) is the identity.  The law requires a common transaction, ordered
return, and recoverability, not gratuitous mutation.
The bootstrap and monitor reads must recover the same update law:

\[
R_{bootstrap}S_{bootstrap}(\mathcal U)
\sim\mathcal U\sim
R_{monitor}S_{monitor}(\mathcal U),
\qquad
T\circ\mathcal U_{bootstrap}=\mathcal U_{monitor}\circ T.
\]

Consequently,

\[
TerminalClose(\tau)
\Longrightarrow
Decision_{\mathcal U}(\tau)
\land CoherentCommit_{\Xi}(\tau)
\land Receipt_{\Xi}(\tau).
\]

Its component order is

\[
\Sigma^\star
\prec
\Delta K_t\to Test\to Return
\prec
\Delta\mathcal O_t\to Test\to Return
\prec
\Delta\mathcal T_t\to Test\to Return
\prec
\Delta\mathcal A_t\to Test\to Return
\prec
\Delta B_t\to Test\to Return
\prec
\Delta\Xi_t\to Test\to Return.
\]

No arrow in this second line is executed by proving the theorem.

## BRAIN model law

Let the implementation pass first freeze the newest core, operators, and the
*finished* pile:

\[
H^\star=
\bigl(h(K^\star),h(\mathcal O^\star),h(\Sigma^\star)\bigr).
\]

The two Z3 models are different translations of the same frozen authority,
not copies of one another:

\[
Z^P_t=\tau_P(K^\star,\mathcal O^\star,\Sigma^\star),
\qquad
Z^S_t=\tau_S(K^\star,\mathcal O^\star,\Sigma^\star;Z^S_{old}).
\]

\(Z^S_{old}\), translated from the older PIE repository, is historical
provenance.  It does not override the three current anchors.  Let
\(\chi_{PS}\) map the typed coordinates shared by the two projections.  BRAIN
is synchronized when

\[
\boxed{
Sync_B
\iff
Sat(Z^P_t)\land Sat(Z^S_t)
\land
\chi_{PS}\circ U_P=U_S\circ\chi_{PS}
\land
Anchor(Z^P_t)=H^\star=Anchor(Z^S_t).
}
\]

The coordinates preserved by \(\chi_{PS}\) are constraint identifiers and
types, authority owner, transaction identity, closure verdict, residue verdict,
and witness class.  Byte identity is neither required nor sufficient.

This completes the *planned BRAIN update object* \(\Delta B_t\).  BRAIN owns
the models and returns their typed faces.  It does not own scheduling,
transaction order, commit, or promotion.

## Orchestration update law

The PIEsolver projection \(Z^S_t\) is BRAIN state.  The operation that mutates,
solves, compares, returns, and commits that state belongs to the distinct
orchestration resident \(\mathcal A_t\).  Its planned update object is
\(\Delta\mathcal A_t\).  Safety does not mean refusing mutation; it means that
orchestration places the mutation inside the recoverable update transaction:

\[
\begin{aligned}
&Freeze(H^\star,B_t)
\prec Begin_{\Xi}(\tau)
\prec Mutate(Z^S_t,\Delta B_t)\\
&\prec Compile(Z^P_t)
\prec Solve(Z^P_{t+1},Z^S_{t+1})
\prec Verify_{\chi_{PS}}
\prec Return
\prec (Promote\ \lor\ CarryResidue)
\prec Commit_{\Xi}(\tau).
\end{aligned}
\]

The solver may therefore participate in certifying its own update, but it is
not its only witness.  This certificate is an orchestration result over BRAIN
state:

\[
\boxed{
Cert_{\mathcal A}(\Delta Z^S_t)
\iff
LiveMutation(\Delta Z^S_t)
\land Recover(B_t)
\land Sync_B(B_{t+1})
\land
\bigl(Promote(B_{t+1})\ \underline\lor\ CarryResidue(\Delta Z^S_t)\bigr).
}
\]

Their interface is explicitly typed:

\[
Cmd_{\mathcal A\to B}(\tau,op,H^\star,candidate)
\longrightarrow
Result_{B\to\mathcal A}(\tau,faces,witness,\rho).
\]

Thus \(\mathcal A_t\neq B_t\): orchestration owns the schedule and transaction;
BRAIN owns models and generated or checked faces.

## Conjugate specification law

A planned update is not fully specified by its positive face alone. For a
chosen projector \(\Pi\), let \(Q=1-\Pi\) and

\[
D^+_{\Pi}(X)=\Pi X\Pi,
\qquad
D^-_{\Pi}(X)=QXQ,
\qquad
I_{\Pi}(X)=\Pi XQ+QX\Pi.
\]

The whole is conserved:

\[
X=D^+_{\Pi}(X)+I_{\Pi}(X)+D^-_{\Pi}(X).
\]

The complement conjugation \(J_{\Pi}:\Pi\leftrightarrow Q\) is involutive and
targeted:

\[
J_{\Pi}^2=1,
\qquad
J_{\Pi}(X)=X,
\qquad
J_{\Pi}(I_{\Pi})=I_{\Pi},
\]

while

\[
J_{\Pi}(D^+_{\Pi})=D^-_{\Pi},
\qquad
J_{\Pi}(D^-_{\Pi})=D^+_{\Pi}.
\]

Thus positive enforcement (what the update must be) and negative enforcement
(what it must not be) are conjugate descriptions. They must agree on the fixed
invariant/interface. The invariant selects the inversion rather than an
unconstrained negation selecting itself. More generally, for chosen invariant
\(H\), define

\[
\mathcal J_H=
\{J:J^2=1,\ H\circ J=H,\ J(\Sigma^+)=\Sigma^-\}.
\]

If \(|\mathcal J_H|=1\), inversion is forced. If several members survive, the
system carries their OR. If none survive, the proposed positive/negative pair
is inconsistent. Coordinated inversion acts on the atoms and their glue; this
is the same constraint exposed by De Morgan conjugacy, where negating only the
atoms without changing the connective does not preserve the statement.

Every planned PIEplugin update therefore carries

\[
(\Sigma^+,\Sigma^-,H,J_H,Fix(J_H),\rho_J).
\]

The same conjugacy contract must be recoverable through three different typed
realizations.  Define

\[
\mathfrak C_H^K
=(\Sigma^+,\Sigma^-,H,Fix(J_H),\rho_J),
\qquad
\mathfrak C_H^{\mathcal O}=J_H,
\]

and let the tool realization be

\[
\mathfrak C_H^{\mathcal T}:
(\Sigma^+,\Sigma^-,H)
\longmapsto
(J_H,Fix(J_H),\rho_J,w_H),
\]

where \(w_H\) witnesses involution, preservation of \(H\), exchange of the
diagonal faces, and preservation of the interface.  Binding means

\[
id(\mathfrak C_H^K)
=id(\mathfrak C_H^{\mathcal O})
=id(\mathfrak C_H^{\mathcal T}),
\qquad
type(\mathfrak C_H^K),
type(\mathfrak C_H^{\mathcal O}),
type(\mathfrak C_H^{\mathcal T})
\text{ remain distinct}.
\]

Thus the core describes and owns the invariant law, the operator transforms,
and the tool executes and returns a witness.  BRAIN consumes or checks this
contract; orchestration schedules the tool and records its consequence.  A
generic operator-to-tool edge or the mere presence of tool files is not an
executable conjugacy binding.  That edge closes only when a named registry
entry resolves to a callable route carrying this exact contract identity.

This pattern does not merge the update objects. \(\Delta B_t\) constructs and
checks the conjugate model faces. \(\Delta\mathcal A_t\) schedules only the
targeted mutations selected by that returned invariant and records their
consequence.

The law is underdefined one level higher: choosing \(H\), equivalently choosing
the layer/projector, is not fixed by the law operating below it. The unmarked
next layer is the carried residue, not an error in the closed lower layer.

### LANGUAGE instantiation

The ingested `serena_nl_translation_v0_1` pile supplies an exact toy instance:

\[
N:\mathrm{word}^{\star}\to\mathbb N
\]

is the shared invariant, while English, Latin, and the additional tested
grammars have different composition and \(I_X\) residue. The toy recovers the
same count/base and distinct grammar-specific residue. It therefore witnesses
conjugate representation under a known invariant. It does **not** yet prove
that an arbitrary document's Ratio Construendi construction face is the right
invariant; that generalization still owes \(\Pi_X\), a manufactured exterior,
and cross-generation certification.

Consequently, no implementation of this pile may begin until both Z3
projections have been synchronized against \(H^\star\).  Only after that gate
may a child pass intersect the PIEsolver model, prison-array specification, and
the still-unwritten Serena PDF/Word/natural-language Epoch-5/\(Sort_2\)
translation specification.

## Operating-system corollary

The same structure is an operating-system/control-plane decomposition:

\[
PIEHostOS_t
=
(K_t,\mathcal O_t,\mathcal T_t,\mathcal A_t,B_t,\Xi_t;E_t,\rho_t).
\]

Here \(K_t\) is the kernel/trusted base, \(\mathcal O_t\) the operator or
system-call ABI, \(\mathcal T_t\) executable services and drivers,
\(\mathcal A_t\) the scheduler/process/service/update coordinator, \(B_t\)
the cognitive subsystem containing sandboxed generators, warden, solver,
plugin model, and translation surfaces, and \(\Xi_t\)
the filesystem/journal/registry/recovery state.  The typed edges \(E_t\) are
handles, IPC channels, capabilities, and authority boundaries; \(\rho_t\) is
pending I/O, uncommitted work, error state, or a carried child.

An active PIE cell is therefore a bounded process/job object.  A route creates
that process and assigns capabilities; return is world/I/O completion followed
by recoverable commit.  Codex is a replaceable user-space integration process,
not the owner of temporal continuity.  Consequently Codex compaction or process
replacement need not destroy the active task provided \(\Xi_t\) can recover it.

Under a Windows projection, these roles correspond respectively to the NT
kernel/executive, Native API and system-call contracts, services/executables/
drivers, scheduler plus Process Manager/Service Control Manager/I/O Manager,
AppContainer- or Job-Object-like generative processes, the Security Reference
Monitor, and NTFS/Registry/Event Log/journal/restart state.  This is a typed
structural correspondence: it does not claim that the present plugin already
implements those facilities.

## Proof sketch

1. Without \(D_{\mathcal P}\), implementation begins before the interacting obligations of all six seats are exposed; each local repair can therefore manufacture new hidden interface debt.
2. A dry run preserves the existing implementation while producing typed predicted consequences and residue for every proposed relation.
3. Constraint intersection deletes any trace that breaks core recovery, operator ownership, executable realization, ordered orchestration, warden authority, or lineage continuity.
4. Deletion ablation identifies \(\mathcal B^\star\), so the resulting specification contains only load-bearing constraints.
5. Freezing \(\Sigma^\star\) makes it the comparison surface for the later component-by-component realization.
6. If dry-run output were treated as execution evidence, the comparison surface and the implementation would be the same object; failure could not be constructed. Therefore \(\Delta_{\mathrm{implementation}}=0\) is necessary during the first-order pass.
7. Residue may survive a valid first-order specification seat. It identifies the unbuilt second-order child and does not authorize that child to execute.
8. If that seated specification is useful, it creates a core-update need and enters \(\mathcal U\); otherwise useful structure could disappear without either promotion or typed residue.
9. Co-presence of orchestration and storage does not establish continuity.  The write-ahead order and recoverable parent/successor are required to distinguish continuation from an unrelated fresh execution.
10. One transaction identity plus parent recovery at each seat prevents core, operator, tool, orchestration, BRAIN, and lineage views from describing different updates.
11. A live solver mutation is the candidate entering the update operator.  Refusing mutation does not certify safety; dual-model equivalence, current anchors, parent recovery, and a promotion-or-residue decision do.
12. Terminal closure is therefore later than specification seating: it requires the update decision and a storage-backed, transactionally coherent six-seat return.

Therefore the dry run is a specification compiler, not a substitute for the second-order build. ∎

## Instantiation in this pile

The revised solver witness requires

\[
SpecificationSeated_1=1,
\quad TerminalClose=0,
\quad BridgeRequired=1,
\quad TypedTransport=0,
\quad UsefulData=1,
\quad CoreUpdateNeed=1,
\quad Entered_{\mathcal U}=0,
\quad UpdateDecision=0,
\quad WriteAheadLifecycleSpecified=1,
\quad RecoverableLifecycleImplemented=0,
\quad SixSeatCoherentCommit=0,
\quad LiveSolverMutation=1,
\quad BrainModelGate=0,
\quad OrchestrationUpdateSpecified=1,
\quad OrchestrationBrainInterfaceTyped=1,
\quad OrchestrationSolverUpdateCertified=0,
\quad SerenaNLSourceAdmitted=1,
\quad NumberInvariantToyCertified=1,
\quad ConjugacyPatternSpecified=1,
\quad GeneralDocumentInvariantForced=0,
\quad CurrentAnchorBinding=0,
\quad ProtectedBootstrapRestored=1,
\quad Started_2=0,
\quad SimulationAsExecution=0.
\]

Ratio Construendi selected

\[
\Gamma^\star=\texttt{bridge\_recovery}
\]

under the minimal basis

\[
\{\text{diagnostic fit},\text{invariant preservation},
\text{trajectory accounting},\text{witness realization},
\text{provenance binding}\}.
\]

Thus this pass seats the specification as
`FIRST_ORDER_SPECIFICATION_SEATED_CORE_UPDATE_OPEN`; it does not terminally
close.  The useful result creates a core-update need.  The typed Serena →
MCP-Solver → PIE Host transport remains the uninstantiated second-order child,
while entry of this specification into the already-existing update operator is
the open parent obligation.  Protected-bootstrap restoration is recorded as an
observation, not promoted into a compliance verdict.
