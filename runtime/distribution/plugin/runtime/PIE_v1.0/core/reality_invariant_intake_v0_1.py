from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Invariant:
    label: str
    equation: str
    meaning: str
    route_pressure: str


@dataclass(frozen=True)
class Rule:
    label: str
    equation: str
    meaning: str


@dataclass(frozen=True)
class RouteStep:
    index: int
    label: str
    equation: str
    meaning: str


STATUS = [
    "audit-side domain intake for the completed typed operator ring",
    "core ring is not changed here",
    "mechanism remains the v0_4 ring",
    "invariants enter as legality pressure",
    "output is the route taken to reconcile the invariant pack",
    "strict transport is faithful recoverability, not probability preservation alone",
    "mode seating now descends through stationary self-check and epoch-selection descent",
]


REALITY_INVARIANTS = [
    Invariant(
        "I_cov",
        "E[X] = 0 iff E[T(X)] = 0 for admissible frame change T",
        "law does not depend on arbitrary coordinates / representation",
        "all faces must be compared up to admissible representation change",
    ),
    Invariant(
        "I_act",
        "delta S = 0",
        "stationary action for reversible / lawful evolution",
        "legal reversible routes must be stationary under allowed variation",
    ),
    Invariant(
        "I_stab",
        "delta^2 S determines stable / unstable / neutral modes",
        "second variation decides persistence of a stationary route",
        "stationary routes must be classified by stability, not merely found",
    ),
    Invariant(
        "I_cons",
        "partial_mu J^mu = 0",
        "generic continuity / conservation equation",
        "transport and carry must account for what is conserved",
    ),
    Invariant(
        "I_caus",
        "|v_signal| <= c",
        "finite lawful propagation",
        "carry cannot be instant magic; transport must be lawful",
    ),
    Invariant(
        "I_prob",
        "U_dagger U = I,    sum_i p_i = 1",
        "normalization / unitarity / probability accounting",
        "readout and evolution cannot leak total probability",
    ),
    Invariant(
        "I_ent",
        "dot S_tot >= 0",
        "entropy arrow under closed total accounting",
        "closed accounting must carry mixing / decoherence / thermalization pressure",
    ),
    Invariant(
        "I_diss",
        "dot F <= 0",
        "dissipative descent when free energy is the right potential",
        "irreversible relaxation is downhill, not stationary-action closure",
    ),
    Invariant(
        "I_erase",
        "E_erase >= k_B T ln 2",
        "erasure has cost",
        "deletion is not free; non-erasure must carry cost/residue",
    ),
    Invariant(
        "I_obs",
        "H_int = 0 => no transferred readout",
        "observation requires coupling",
        "rendered readout requires interaction and is not the whole object",
    ),
]


MINIMAL_REALITY_INTAKE = Rule(
    "I_reality_min",
    "I_reality_min = {delta S = 0, delta^2 S, partial_mu J^mu = 0, dot S_tot >= 0, H_int != 0 for readout}",
    "minimal reality intake for route finding",
)


INTAKE_RULES = [
    Rule(
        "Faith_transport_I",
        "Faith_transport_I(T_cont, R_rec; K) = 1 iff R_rec o T_cont = Id on Adm_dom(K)",
        "strict non-erasure requires faithful recoverability, not only preserved normalization",
    ),
    Rule(
        "I_reality",
        "I_reality = {I_cov, I_act, I_stab, I_cons, I_caus, I_prob, I_ent, I_diss, I_erase, I_obs}",
        "full invariant pack entering through audit side",
    ),
    Rule(
        "I_gen",
        "I_gen = I_reality",
        "generic intake law; the system speaks only through invariant-preserving descendants",
    ),
    Rule(
        "RealityOK",
        "RealityOK(Y) = 1 iff Audit_min(Y) preserves or derives from I_gen",
        "a reality-facing artifact is legal only if the audit can carry the invariant pack",
    ),
    Rule(
        "InvOK",
        "InvOK(Z; I_gen) = 1 iff del(I_i from Z) => rho_i for every active invariant I_i",
        "an invariant is active when deleting it changes the next legal operation",
    ),
    Rule(
        "Cat_reality",
        "Cat_reality(X) = {Pi in Cat(X) : InvOK(All_split(X; Pi); I_gen)}",
        "legal face category after invariant pressure",
    ),
    Rule(
        "E_face_I",
        "E_face_I[Pi] = E_face[Pi] + Penalty_I[Pi]",
        "selection score after invariant penalties",
    ),
    Rule(
        "Pi_star_I",
        "Pi_star_I = mu(Cat_reality(X)) = argmin_{Pi in Cat_reality(X)} E_face_I[Pi]",
        "canonical selected face after reality intake",
    ),
]


DESCENDANT_READS = [
    Rule(
        "PiXPi_reality",
        "Pi X Pi is reality-facing only through I_obs + I_cov + Pi_star_I",
        "readable face must be coupled, representation-stable, and canonically selected",
    ),
    Rule(
        "I_X_reality",
        "I_X is reality-facing only through I_obs + I_cons + I_caus + I_erase",
        "interface must carry coupling, conservation, finite transport, and deletion cost",
    ),
    Rule(
        "QXQ_reality",
        "QXQ is reality-facing only through I_cov + I_cons + I_ent + I_erase",
        "unread complement must remain lawfully accounted, not erased for free",
    ),
    Rule(
        "Render_reality",
        "Render_face_I(S_exact, F_face) = I_F only if H_int != 0",
        "rendered face requires interaction; readout is not the whole object",
    ),
    Rule(
        "Transport_reality",
        "Transport_nonerase_I = Transport_nonerase constrained by I_cons + I_caus + I_prob + I_erase + Faith_transport_I",
        "runtime carry must conserve, propagate lawfully, normalize, account for deletion, and remain faithfully recoverable",
    ),
]


ROUTE = [
    RouteStep(
        1,
        "Audit intake",
        "Audit_min(I_gen) = (Extract(I_gen), WrongFace(I_gen), DeleteStress(I_gen), Carry_iter(I_gen), rho(I_gen))",
        "invariants enter as audit-side legality pressure",
    ),
    RouteStep(
        2,
        "Build reality face category",
        "Face_cat_I(X) = Cat_reality(X)",
        "candidate faces are admitted only if invariant deletion produces typed residue",
    ),
    RouteStep(
        3,
        "Canonical reality selection",
        "Canon_select_I(X) = Pi_star_I",
        "mu selects the minimal lawful face after invariant penalties",
    ),
    RouteStep(
        4,
        "Reality all-split",
        "All_split_I(X; Pi_star_I) = (Pi_star_I X Pi_star_I, I_X, QXQ)",
        "readable face, interface, and unread complement are all constrained by the invariant pack",
    ),
    RouteStep(
        5,
        "Mode selection",
        "Mode_I = reversible if Mode_rev_self(C_t, P_t; K) passes; dissipative if Mode_diss_select(e; K) passes; residue otherwise",
        "stationary self-check seats the reversible lane; epoch-selection descent seats the dissipative lane",
    ),
    RouteStep(
        6,
        "Transport and faithful non-erasure",
        "Transport_nonerase_I(S_iter_t, S_any) = (T_cont constrained by I_cons/I_caus/I_prob, N_del constrained by I_erase/I_ent), strict closure only if Faith_transport_I(T_cont, R_rec; K)",
        "carry and deletion accounting are forced before closure, but strict lawful use also requires faithful recoverability",
    ),
    RouteStep(
        7,
        "Render with coupling",
        "Render_face_I(S_exact, F_face) = I_F,    allowed only if I_obs passes",
        "no interaction means no transferred readout",
    ),
    RouteStep(
        8,
        "Close or carry residue",
        "Close_I(X) = Close_one(X) if all active invariants pass, else rho_I",
        "the output is lawful closure or typed invariant residue",
    ),
]


OUTPUT = [
    Rule(
        "Route_reality",
        "Route_reality(X) = Audit_min(I_gen) -> Cat_reality(X) -> Pi_star_I -> All_split_I -> Mode_I -> Transport_nonerase_I(Faith_transport_I) -> Render_face_I -> Close_I/rho_I",
        "the route the completed ring takes to reconcile the invariant pack",
    ),
    Rule(
        "rho_I",
        "rho_I = typed residue of invariants that cannot be jointly closed by the current route",
        "failed reconciliation is not discarded; it becomes typed invariant residue",
    ),
]


def render_txt() -> str:
    lines: list[str] = []
    lines.append("REALITY_INVARIANT_INTAKE_v0_1")
    lines.append("")
    lines.append("STATUS")
    for item in STATUS:
        lines.append(f"  {item}")
    lines.append("")
    lines.append("REALITY INVARIANTS")
    for item in REALITY_INVARIANTS:
        lines.append(f"  {item.label}")
        lines.append(f"    {item.equation}")
        lines.append(f"    meaning: {item.meaning}")
        lines.append(f"    route pressure: {item.route_pressure}")
    lines.append("")
    lines.append("MINIMAL REALITY INTAKE")
    lines.append(f"  {MINIMAL_REALITY_INTAKE.label}")
    lines.append(f"    {MINIMAL_REALITY_INTAKE.equation}")
    lines.append(f"    meaning: {MINIMAL_REALITY_INTAKE.meaning}")
    lines.append("")
    lines.append("INTAKE RULES")
    for item in INTAKE_RULES:
        lines.append(f"  {item.label}")
        lines.append(f"    {item.equation}")
        lines.append(f"    meaning: {item.meaning}")
    lines.append("")
    lines.append("DESCENDANT READS")
    for item in DESCENDANT_READS:
        lines.append(f"  {item.label}")
        lines.append(f"    {item.equation}")
        lines.append(f"    meaning: {item.meaning}")
    lines.append("")
    lines.append("RECONCILIATION ROUTE")
    for item in ROUTE:
        lines.append(f"  {item.index}. {item.label}")
        lines.append(f"    {item.equation}")
        lines.append(f"    meaning: {item.meaning}")
    lines.append("")
    lines.append("OUTPUT")
    for item in OUTPUT:
        lines.append(f"  {item.label}")
        lines.append(f"    {item.equation}")
        lines.append(f"    meaning: {item.meaning}")
    return "\n".join(lines) + "\n"


def render_md() -> str:
    def eq(s: str) -> str:
        return "[\n" + s + "\n]\n"

    lines: list[str] = []
    lines.append("# REALITY_INVARIANT_INTAKE_v0_1_EQUATION_VIEW")
    lines.append("")
    lines.append("Audit-side invariant pack for the completed typed operator ring.")
    lines.append("")
    lines.append("## 1. Reality Invariants")
    for item in REALITY_INVARIANTS:
        lines.append(eq(item.equation))
    lines.append("## 2. Minimal Intake")
    lines.append(eq(MINIMAL_REALITY_INTAKE.equation))
    lines.append("## 3. Intake Rules")
    for item in INTAKE_RULES:
        lines.append(eq(item.equation))
    lines.append("## 4. Descendant Reads")
    for item in DESCENDANT_READS:
        lines.append(eq(item.equation))
    lines.append("## 5. Reconciliation Route")
    for item in ROUTE:
        lines.append(eq(item.equation))
    lines.append("## 6. Output")
    for item in OUTPUT:
        lines.append(eq(item.equation))
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    root = Path(__file__).resolve().parent
    txt_path = root / "REALITY_INVARIANT_INTAKE_v0_1.txt"
    md_path = root / "REALITY_INVARIANT_INTAKE_v0_1_EQUATION_VIEW.md"
    txt_path.write_text(render_txt(), encoding="utf-8")
    md_path.write_text(render_md(), encoding="utf-8")
    print(str(txt_path))
    print(str(md_path))


if __name__ == "__main__":
    main()
