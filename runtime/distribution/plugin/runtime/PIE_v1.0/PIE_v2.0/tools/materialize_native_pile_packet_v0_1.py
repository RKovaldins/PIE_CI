"""Transport a native ConstructPile product to its declared package; never construct one."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

OUTPUTS = ["PILE_SPEC_v0_1.json", "PILE_READ_v0_1.md", "FACTORY_RECEIPT_v0_1.json",
           "SOURCE_SNAPSHOT_v0_1.json", "CONSTITUENT_LEDGER_v0_1.json",
           "CONSTITUENT_LEDGER_v0_1.md", "FACTORY_EXECUTION_v0_1.json",
           "MATERIALIZATION_CHECK_v0_1.json"]


def ref(path):
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--witness", required=True, type=Path)
    parser.add_argument("--witness-sha256", required=True)
    args = parser.parse_args()
    source, witness = args.input.resolve(), args.witness.resolve()
    package = source.parent
    v2 = Path(__file__).resolve().parents[1]
    if not package.is_relative_to(v2 / "piles"):
        raise ValueError("output package must be inside this repository's piles directory")
    if ref(witness)["sha256"] != args.witness_sha256:
        raise ValueError("native witness bytes do not match the returned binding")
    inputs = json.loads(source.read_text(encoding="utf-8"))
    for item in inputs["sources"]:
        if ref(Path(item["path"]))["sha256"] != item["sha256"]:
            raise ValueError("source changed: " + item["path"])
    actual = json.loads(witness.read_text(encoding="utf-8"))
    def find(value):
        if isinstance(value, dict):
            if value.get("port") == "ConstructedPile" and value.get("pile_constructed") is True:
                yield value
            else:
                for child in value.values():
                    yield from find(child)
        elif isinstance(value, list):
            for child in value:
                yield from find(child)
    products = list(find(actual))
    if not products or any(p != products[0] for p in products):
        raise ValueError("expected one unambiguous actual native product")
    product = products[0]
    expected = {"schema": "pie_v2_constraint_pile_spec_v0_1", **inputs["specification"]}
    if product["pile"] != expected:
        raise ValueError("native pile differs from source input")
    def put(name, data):
        path = package / name
        text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        encoded = text.encode("utf-8")
        if path.exists():
            if path.read_bytes() != encoded:
                raise ValueError("refusing to overwrite: " + str(path))
        else:
            path.write_bytes(encoded)
    pile, receipt = product["pile"], product["factory_receipt"]
    put("PILE_SPEC_v0_1.json", pile)
    put("FACTORY_RECEIPT_v0_1.json", receipt)
    put("SOURCE_SNAPSHOT_v0_1.json", product["source_snapshot"])
    put("FACTORY_EXECUTION_v0_1.json", {"execution_witness": ref(witness), "actual_native_product": product})
    put("CONSTITUENT_LEDGER_v0_1.json", {"pile_id": pile["pile_id"], "constituents": pile["constituents"]})
    ledger = ["# Attributed update-intake constituents\n"]
    for c in pile["constituents"]:
        ledger += [f"## {c['id']} — {c['label']}\n", f"Reference: {c['reference']}.\n",
                   "Source contribution: " + c["source_contribution"] + "\n",
                   "PIE inference: " + c["pie_inference"] + "\n",
                   "User connection: " + c["user_cross_connection"] + "\n",
                   "Boundary: " + c["attribution_boundary"] + "\n"]
    put("CONSTITUENT_LEDGER_v0_1.md", "\n".join(ledger))
    read = ["# PIE v2.0 update pile — OpenCode results\n",
            "[Staging and submission gate](STAGING_v0_1.md) · [Typed pile](PILE_SPEC_v0_1.json) · [Native receipt](FACTORY_RECEIPT_v0_1.json)\n",
            "Parent authority: [architecture](../../architecture/PILE_READ_v0_1.md). Parent plan: [verbatim update plan](../../architecture/PIE_V2_0_UPDATE_PLAN_v0_1.md).\n",
            f"`{pile['pile_id']}`: {len(pile['residents'])} residents, {len(pile['hyperedges'])} joint edges, {len(pile['constituents'])} constituents.\n",
            f"Native closure: `{receipt.get('closure')}`. No implementation candidate results were pre-filled.\n",
            "## Joint update pressure\n"]
    read += ["- **" + r["id"] + "**: " + r["relation"] for r in pile["residents"]]
    read += ["\n## Handoff\n", "This is the staged update-intake object, not a finished executable plan or installed successor. Finish exact source/interface bindings and compare the candidate under the unchanged authority before submitting the source-backed plan to the update carrier. No runtime edits, installation, Git push or promotion occurred.\n",
             "The native source snapshot, constituent ledger, materialization check and immutable factory witness make this package recoverable without reconstructing the conversation. Original OpenCode packets remain intact.\n"]
    put("PILE_READ_v0_1.md", "\n".join(read))
    check = {"native_product_equal_to_input": True, "sources_current": True,
             "candidate_results_supplied": bool(pile.get("candidates")), "implementation_applied": False,
             "execution_witness": ref(witness),
             "outputs": [ref(package / n) for n in OUTPUTS if n != "MATERIALIZATION_CHECK_v0_1.json"]}
    put("MATERIALIZATION_CHECK_v0_1.json", check)
    print(json.dumps({"closure": receipt.get("closure"), "sources_current": True,
                      "native_product_equal_to_input": True, "outputs": len(OUTPUTS)}))


if __name__ == "__main__":
    main()
