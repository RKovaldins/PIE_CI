from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).parent
GENERATED = ROOT / "generated"
PARENT = GENERATED / "pie_v1_z3_items.json"
OUTPUT = GENERATED / "pie_v1_z3_items_v0_2.json"
RECEIPT = GENERATED / "pie_v1_z3_items_v0_2_receipt.json"


PROMOTED_ITEM = """# PIE bootstrap v0.2: promoted witness seating and readable-closure split.
pie_equation_witness = {
    'I_cov': ForAll([pie_x], pie_E_zero(pie_x) == pie_E_zero(pie_T(pie_x))),
    'I_act': pie_delta_S == 0,
    'I_stab': pie_stability_mode == If(pie_delta2_S > 0, 1, If(pie_delta2_S < 0, -1, 0)),
    'I_cons': pie_divergence_J == 0,
    'I_caus': And(pie_c > 0, Abs(pie_v_signal) <= pie_c),
    'I_prob': And(
        pie_compose(pie_dagger(pie_U), pie_U) == pie_I,
        pie_probability_total == 1
    ),
    'I_ent': pie_entropy_rate >= 0,
    'I_diss': pie_free_energy_rate <= 0,
    'I_erase': And(
        pie_k_B > 0,
        pie_temperature >= 0,
        pie_ln2 > 0,
        pie_erase_energy >= pie_k_B * pie_temperature * pie_ln2
    ),
    'I_obs': Implies(pie_H_int == 0, Not(pie_transferred_readout)),
}

for pie_name, pie_witness in pie_equation_witness.items():
    solver.add(pie_preserved_or_derived[pie_name] == pie_witness)

pie_witness_count = Sum([
    If(pie_equation_witness[name], 1, 0)
    for name in pie_invariant_labels
])
pie_internal_close = pie_close_one
pie_readable_close = And(
    pie_internal_close,
    pie_render_allowed,
    pie_transferred_readout
)
pie_readout_residue = And(
    pie_internal_close,
    Not(pie_readable_close)
)

variables['Witness_count'] = pie_witness_count
variables['Internal_close'] = pie_internal_close
variables['Readable_close'] = pie_readable_close
variables['readout_residue'] = pie_readout_residue
"""


def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parent_bytes = PARENT.read_bytes()
    parent_items = json.loads(parent_bytes.decode("utf-8"))
    if not isinstance(parent_items, list) or not parent_items:
        raise ValueError("parent bootstrap must be a non-empty JSON list")
    if not str(parent_items[-1]).startswith(
        "# Export the current externalized model state"
    ):
        raise ValueError("parent bootstrap no longer ends at the expected export seat")
    if PROMOTED_ITEM in parent_items:
        raise ValueError("promotion already exists in the parent bootstrap")

    promoted_items = [*parent_items[:-1], PROMOTED_ITEM, parent_items[-1]]
    output_text = json.dumps(promoted_items, indent=2, ensure_ascii=False) + "\n"
    OUTPUT.write_text(output_text, encoding="utf-8")

    receipt = {
        "schema": "pie_solver_bootstrap_promotion_receipt_v0_2",
        "parent": {
            "path": str(PARENT),
            "sha256": digest_bytes(parent_bytes),
            "item_count": len(parent_items),
        },
        "output": {
            "path": str(OUTPUT),
            "sha256": digest_bytes(output_text.encode("utf-8")),
            "item_count": len(promoted_items),
        },
        "operation": "insert_before_export",
        "inserted_index": len(parent_items) - 1,
        "parent_preserved": PARENT.read_bytes() == parent_bytes,
        "promotions": [
            "equation_witness_to_invariant_admission",
            "internal_closure",
            "readable_closure",
            "readout_residue",
        ],
    }
    RECEIPT.write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
