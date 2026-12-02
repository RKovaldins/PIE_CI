"""Shared, source-bound assessment machinery for two different domains."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_GRAMMAR = HERE.parent / "executable_linguistic_composition_v0_1/composition.py"
DEFAULT_GRAMMAR_SHA256 = "306ff98b0e7ceedb73a5bcc3334d62ed4d5c3eb9fc0d6fb7e1cf2af0e003bd45"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def source(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def check_source(ref):
    if source(ref["path"])["sha256"] != ref["sha256"]:
        raise ValueError("stale source: " + ref["path"])
    return Path(ref["path"]).read_bytes()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def grammar(path=DEFAULT_GRAMMAR, expected_sha256=DEFAULT_GRAMMAR_SHA256):
    """Rebind path explicitly; a changed interpreter needs its current hash."""
    check_source({"path": str(path), "sha256": expected_sha256})
    spec = importlib.util.spec_from_file_location("pie_bound_composition", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def gate(identity, value, detail="", *, mandatory=True):
    if value is not None and type(value) is not bool:
        raise ValueError("gate value must be bool or None")
    return {"id": identity, "status": "NEEDS_BINDINGS" if value is None else "PASS" if value else "FAIL",
            "mandatory": mandatory, "detail": detail}


def assess(domain, artifact, authority, gates, features, weights, residue=(), cost=None):
    """S=100 sum(w_i f_i)/sum(w_i), conditional on every mandatory gate.

    Missing weighted observations withhold the score. Unweighted diagnostics
    and optional evidence gaps remain in the report. A weight is an engineering
    decision, not a law inferred from literature.
    """
    if not weights or any(type(w) not in (int, float) or not math.isfinite(w) or w <= 0 for w in weights.values()):
        raise ValueError("positive finite declared weights required")
    for key, value in features.items():
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1):
            raise ValueError("feature must be None or a finite number in [0,1]: " + key)
    ids = [g["id"] for g in gates]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate gate id")
    failed = [g["id"] for g in gates if g["mandatory"] and g["status"] == "FAIL"]
    missing = [g["id"] for g in gates if g["mandatory"] and g["status"] == "NEEDS_BINDINGS"]
    missing_features = [key for key in weights if features.get(key) is None]
    status = "REJECTED" if failed else "NEEDS_BINDINGS" if missing or missing_features else "ADMITTED"
    score = None if status != "ADMITTED" else round(100 * sum(weights[k]*features[k] for k in weights)/sum(weights.values()), 6)
    return {"schema": "mechanism-assessment-v0.1", "domain": domain,
            "artifact_sha256": digest(artifact), "authority_sha256": digest(authority),
            "status": status, "mechanism_score": score, "score_kind": "DECLARED_ENGINEERING_RUBRIC",
            "gates": gates, "features": features, "weights": weights,
            "score_equation": "100*sum(w_i*f_i)/sum(w_i), only after mandatory gates pass and weighted features are observed",
            "failed_gates": failed, "missing_gates": missing, "missing_features": missing_features,
            "cost": cost or {}, "residue": list(residue),
            "implementation": source(__file__)}
