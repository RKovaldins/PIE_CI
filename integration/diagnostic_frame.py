"""One observation frame applied to both unbound and integrated controllers.

Each value is recovered from retained trial reports or current source bytes.
The legacy sector names are interface coordinates of the existing four-stage
PIE composition; they do not supply historical measurements to this experiment.
"""
import hashlib
from pathlib import Path


def native_execution(sigma):
    return float(sigma["observations"]["normal"]["status"] == "EXECUTED")


def duplicate_guard(sigma):
    return float(sigma["observations"]["duplicate"]["status"] == "DUPLICATE")


def recovery_return(sigma):
    return float(sigma["observations"]["recover"]["status"] == "RECOVERED_EXECUTED")


def consequence_reused(sigma):
    return float(sigma["measurements"]["original_consequence_reused"])


def source_bindings(sigma):
    return float(all(Path(row["path"]).is_file() and
                     hashlib.sha256(Path(row["path"]).read_bytes()).hexdigest() == row["sha256"]
                     for row in sigma["source_refs"]))


def cycle_index(sigma):
    """Recorded protocol position; explicitly quotiented as alignment metadata."""
    return float(sigma["state_diagnostics"]["cycle"])


def native_integrity(sigma):
    value = sigma.get("native_readout")
    return None if value is None else float(value["receipt_integrity"])


def binding_obstruction(sigma):
    value = sigma["observations"]["normal"]
    return 1.0 if value.get("reason") == "RUNTIME_ENTRYPOINT_UNBOUND" else None
