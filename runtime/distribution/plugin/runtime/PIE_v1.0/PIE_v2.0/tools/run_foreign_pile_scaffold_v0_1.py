from __future__ import annotations

"""Foreign-pile falsification test, step 1: generate theory-import packets for a
deliberately unrelated set of domains by DRIVING the seated scaffold's
build_packet (not hand-authoring the structure). I supply only the compact
per-domain spec (domain facts); the scaffold builds the D_k..Prov_k packet."""

import importlib.util
import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]  # PIE_v1.0
SCAFFOLD = REPO / "EPOCH 5" / "specialized tools" / "run_epoch_5_theory_import_scaffold_v0_2.py"
OUT_DIR = REPO / "candidates" / "theory_import_packets_foreign_v0_1"
INDEX_JSON = OUT_DIR / "THEORY_IMPORT_PACKET_INDEX_foreign_v0_1.json"


def load_scaffold():
    spec = importlib.util.spec_from_file_location("epoch5_theory_import_scaffold_v0_2", SCAFFOLD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Compact, honest, un-PIE-shaped domain specs (same shape as the scaffold's own THEORY_SPECS).
# Deliberately unrelated domains: media, aesthetics, social/economic, thermodynamics, a game.
FOREIGN_SPECS: list[dict[str, Any]] = [
    {
        "theory_id": "P_movie_making",
        "label": "Movie Making",
        "priority": 10,
        "phase": "structural_bridge",
        "family": "media_production",
        "domain_hint": "narrative film production: converting story, capital, and labor into an audience-affecting time-based artifact",
        "suggested_mechanism_axes": ["three-act / story structure", "production pipeline development->shoot->post", "audience attention and engagement dynamics"],
        "suggested_observables": ["box office / viewership", "engagement-retention curve over runtime", "budget vs revenue (ROI)"],
        "theory_specific_witnesses": ["W_story_structure", "W_production_pipeline", "W_audience_response"],
    },
    {
        "theory_id": "P_music_theory",
        "label": "Music Theory",
        "priority": 11,
        "phase": "structural_bridge",
        "family": "structural_aesthetic",
        "domain_hint": "organization of pitch, harmony, and rhythm over time",
        "suggested_mechanism_axes": ["harmonic series and integer frequency ratios", "scale and temperament (12-TET step 2^(1/12))", "voice-leading tension and resolution"],
        "suggested_observables": ["consonance/dissonance", "tonal center / key", "rhythmic meter and phrase structure"],
        "theory_specific_witnesses": ["W_harmonic_ratio", "W_temperament", "W_tension_resolution"],
    },
    {
        "theory_id": "P_marketing_theory",
        "label": "Marketing Theory",
        "priority": 12,
        "phase": "near_observable",
        "family": "social_economic",
        "domain_hint": "how offerings reach, persuade, and retain audiences in a market",
        "suggested_mechanism_axes": ["4P marketing mix", "segmentation-targeting-positioning", "Bass diffusion dN/dt=(p+q N/M)(M-N)"],
        "suggested_observables": ["adoption curve N(t)", "customer lifetime value CLV", "price elasticity of demand"],
        "theory_specific_witnesses": ["W_diffusion", "W_segmentation", "W_retention"],
    },
    {
        "theory_id": "P_ideal_gas",
        "label": "Ideal Gas Law",
        "priority": 13,
        "phase": "near_observable",
        "family": "thermodynamics",
        "domain_hint": "equilibrium thermodynamics of a dilute non-interacting gas",
        "suggested_mechanism_axes": ["kinetic theory of collisions", "equation of state PV=nRT", "equipartition of energy"],
        "suggested_observables": ["pressure P", "volume V", "temperature T", "amount n"],
        "theory_specific_witnesses": ["W_state_equation", "W_equipartition", "W_kinetic_pressure"],
    },
    {
        "theory_id": "P_factorio",
        "label": "Factorio",
        "priority": 14,
        "phase": "structural_bridge",
        "family": "production_logistics",
        "domain_hint": "automated resource -> intermediate -> product factory under throughput and power constraints",
        "suggested_mechanism_axes": ["conservation of material flow", "throughput and bottleneck (Little's law)", "tech-tree progression unlocks"],
        "suggested_observables": ["items per second throughput", "buffer/belt saturation", "power production vs draw"],
        "theory_specific_witnesses": ["W_flow_conservation", "W_bottleneck", "W_tech_progression"],
    },
]


def main() -> int:
    mod = load_scaffold()
    # Build the packet schema/template via the tool, with a minimal cross-domain stub
    # (empty shared-mechanism basis / quotient fields — metadata only, not domain content).
    stub_handoff = {"cross_domain_object": {"shared_mechanism": {}, "quotient_map_fields": []}}
    stub_epoch5 = {"epoch_5_open": True}
    schema = mod.build_schema(stub_handoff, stub_epoch5)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    index_packets = []
    for spec in FOREIGN_SPECS:
        packet = mod.build_packet(spec, schema)
        packet_path = OUT_DIR / f"{spec['theory_id']}_v0_1.json"
        mod.write_json(packet_path, packet)
        index_packets.append({
            "theory_id": spec["theory_id"],
            "label": spec["label"],
            "priority": spec["priority"],
            "phase": spec["phase"],
            "packet_path": str(packet_path.resolve()),
        })

    index = {
        "schema": "theory_import_packet_index_v0_2",
        "epoch": 5,
        "parent_object": "M_star",
        "note": "FOREIGN falsification set: deliberately unrelated domains, scaffold-built (build_packet), not hand-authored. Compare to the theory zoo to test lateral convergence vs method artifact.",
        "packet_count": len(index_packets),
        "packets": index_packets,
        "import_order": [p["label"] for p in index_packets],
    }
    mod.write_json(INDEX_JSON, index)

    print(json.dumps({
        "built": [p["theory_id"] for p in index_packets],
        "out_dir": str(OUT_DIR),
        "index": str(INDEX_JSON),
        "scaffold_reused": str(SCAFFOLD.name),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
