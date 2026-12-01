"""Fin's Factorio and dual-Qwen components.

The legacy factory orchestrator is deliberately lazy.  Importing an independent
component such as ``qwen_guard`` or ``dual_qwen_lineage`` must not construct the
legacy Factorio dependency surface as an import side effect.
"""

from importlib import import_module
from typing import Any


__all__ = [
    "BlueprintScorer",
    "CurvatureField",
    "FactoryOrchestrator",
    "generate_blueprints",
    "sort_world",
]


def __getattr__(name: str) -> Any:
    if name not in __all__:
        raise AttributeError(name)
    return getattr(import_module(".factory", __name__), name)
