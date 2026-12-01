from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "system_state_barcode_v0_1"
JSON_OUT = RUN_DIR / "system_state_barcode_v0_1.json"
MD_OUT = RUN_DIR / "SYSTEM_STATE_BARCODE_RECEIPT_v0_1.md"
TXT_OUT = RUN_DIR / "SYSTEM_STATE_BARCODE_TOKEN_v0_1.txt"
ASCII_OUT = RUN_DIR / "SYSTEM_STATE_BARCODE_ASCII_v0_1.txt"
SVG_OUT = RUN_DIR / "system_state_barcode_v0_1.svg"
TIMESTAMP_FORMAT = "%Y%m%dT%H%M%SZ"
LANE_CYCLE_PATTERN = re.compile(r"LANE_([AB])_CURRENT_CYCLE_(\d+)", re.IGNORECASE)


def canonical_string(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def canonical_hash(obj: Any) -> str:
    return hashlib.sha256(canonical_string(obj).encode("utf-8")).hexdigest()


def sha256_path(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, body: str) -> None:
    path.write_text(body.rstrip() + "\n", encoding="utf-8")


def iso_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def stamp_now() -> str:
    return datetime.now(timezone.utc).strftime(TIMESTAMP_FORMAT)


def git_read(*args: str) -> str | None:
    try:
        completed = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True, check=False)
    except OSError:
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout.strip()


def relative(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def maybe_meta(path: Path) -> dict[str, Any] | None:
    if not path.exists() or not path.is_file():
        return None
    stat = path.stat()
    return {
        "path": relative(path),
        "sha256": sha256_path(path),
        "size_bytes": stat.st_size,
        "modified_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }


def collect_present(paths: Iterable[Path]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for path in paths:
        meta = maybe_meta(path)
        if meta is not None:
            out.append(meta)
    return out


def collect_recent(zone: Path, suffixes: tuple[str, ...], limit: int) -> list[dict[str, Any]]:
    if not zone.exists():
        return []
    files = [path for path in zone.rglob("*") if path.is_file() and path.suffix.lower() in suffixes]
    files.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    out: list[dict[str, Any]] = []
    for path in files[:limit]:
        meta = maybe_meta(path)
        if meta is not None:
            out.append(meta)
    return out


def count_files(zone: Path, suffixes: tuple[str, ...] | None = None) -> int:
    if not zone.exists():
        return 0
    total = 0
    for path in zone.rglob("*"):
        if not path.is_file():
            continue
        if suffixes is not None and path.suffix.lower() not in suffixes:
            continue
        total += 1
    return total


def find_lane_cycles() -> dict[str, int | None]:
    best: dict[str, int | None] = {"A": None, "B": None}
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        match = LANE_CYCLE_PATTERN.search(path.name)
        if not match:
            continue
        lane = match.group(1).upper()
        cycle = int(match.group(2))
        if best[lane] is None or cycle > int(best[lane]):
            best[lane] = cycle
    return {"lane_a_latest_cycle": best["A"], "lane_b_latest_cycle": best["B"]}


def seat_flags() -> dict[str, bool]:
    return {
        "epoch_7_present": (ROOT / "EPOCH 7").exists(),
        "epoch_11_present": (ROOT / "EPOCH 11").exists(),
        "cabbage_universe_present": (ROOT / "CABBAGE UNIVERSE").exists(),
        "theorems_present": (ROOT / "theorems").exists(),
        "intake_present": (ROOT / "intake").exists(),
        "tools_surface_present": (ROOT / "tools" / "MAIN_TOOL_SURFACE_v0_1.md").exists(),
        "operator_owner_present": (ROOT / "operators" / "pie_main_operator_v1_9.py").exists(),
    }


def build_ascii_barcode(bits: str, width: int = 64) -> str:
    rows = [bits[index:index + width] for index in range(0, len(bits), width)]
    glyph_rows = ["".join("█" if bit == "1" else "░" for bit in row) for row in rows]
    return "\n".join(glyph_rows)


def build_svg_barcode(bits: str, label: str) -> str:
    quiet = 16
    bar_width = 2
    bar_height = 120
    text_height = 28
    width = quiet * 2 + len(bits) * bar_width
    height = bar_height + text_height + 16
    x = quiet
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
    ]
    for bit in bits:
        if bit == "1":
            parts.append(f'<rect x="{x}" y="8" width="{bar_width}" height="{bar_height}" fill="#111111"/>')
        x += bar_width
    parts.append(f'<text x="{width / 2:.1f}" y="{bar_height + 24}" text-anchor="middle" font-family="Consolas, monospace" font-size="12" fill="#111111">{label}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def archive_copy(path: Path, stamp: str) -> Path:
    return path.with_name(f"{path.stem}_{stamp}{path.suffix}")


def build_receipt() -> dict[str, Any]:
    roots = {
        "root_readme": ROOT.parent / "README.md",
        "pie_readme": ROOT / "README.md",
        "tool_readme": ROOT / "tools" / "README.md",
        "tool_surface": ROOT / "tools" / "MAIN_TOOL_SURFACE_v0_1.md",
        "tool_registry": ROOT / "tools" / "TOOL_REGISTRY_v0_8.json",
        "operator_owner": ROOT / "operators" / "pie_main_operator_v1_9.py",
        "epoch_7_readme": ROOT / "EPOCH 7" / "README.md",
        "epoch_11_readme": ROOT / "EPOCH 11" / "README.md",
        "cabbage_readme": ROOT / "CABBAGE UNIVERSE" / "README.md",
        "cycle_readme": ROOT / "PIE_LLM_CYCLE_README_v0_1.md",
    }
    anchor_surfaces = collect_present(roots.values())
    recent_surfaces = {
        "epoch_11_exports": collect_recent(ROOT / "EPOCH 11" / "exports", (".json", ".md"), 8),
        "cabbage_universe": collect_recent(ROOT / "CABBAGE UNIVERSE", (".json", ".md", ".py"), 8),
        "theorems": collect_recent(ROOT / "theorems", (".md", ".py", ".json"), 8),
        "root_runs": collect_recent(ROOT / "runs", (".json", ".md"), 8),
    }
    counts = {
        "root_tool_py": count_files(ROOT / "tools", (".py",)),
        "epoch_11_export_json": count_files(ROOT / "EPOCH 11" / "exports", (".json",)),
        "cabbage_universe_json": count_files(ROOT / "CABBAGE UNIVERSE", (".json",)),
        "theorem_files": count_files(ROOT / "theorems", (".md", ".py", ".json")),
        "intake_files": count_files(ROOT / "intake", None),
    }
    git_status = git_read("status", "--short")
    git_branch = git_read("rev-parse", "--abbrev-ref", "HEAD")
    git_commit = git_read("rev-parse", "HEAD")
    source = {
        "generated_at_utc": iso_now(),
        "repo_root": str(ROOT),
        "git": {
            "branch": git_branch,
            "commit": git_commit,
            "dirty": bool(git_status),
            "dirty_lines": git_status.splitlines() if git_status else [],
        },
        "seat_flags": seat_flags(),
        "lane_cycles": find_lane_cycles(),
        "counts": counts,
        "anchor_surfaces": anchor_surfaces,
        "recent_surfaces": recent_surfaces,
    }
    state_hash = canonical_hash(source)
    bits = "".join(f"{int(char, 16):04b}" for char in state_hash)
    ascii_barcode = build_ascii_barcode(bits)
    receipt = {
        "schema": "pie_system_state_barcode_v0_1",
        "tool": "run_system_state_barcode_generator_v0_1.py",
        "generated_at_utc": source["generated_at_utc"],
        "repo_root": source["repo_root"],
        "git": source["git"],
        "seat_flags": source["seat_flags"],
        "lane_cycles": source["lane_cycles"],
        "counts": source["counts"],
        "anchor_surfaces": source["anchor_surfaces"],
        "recent_surfaces": source["recent_surfaces"],
        "state_barcode": {
            "canonical_hash": state_hash,
            "bit_length": len(bits),
            "grouped_hex": " ".join(state_hash[index:index + 8] for index in range(0, len(state_hash), 8)),
            "ascii_rows": ascii_barcode.splitlines(),
            "meaning": "canonical system-state imprint over seated surfaces, live lane cycles, recent receipts, and repo identity",
        },
        "verdict": "SYSTEM_STATE_BARCODE_SEATED",
        "reason": "One compact barcode token now snapshots the current PIE state and leaves behind replayable receipts.",
    }
    receipt["sha256"] = canonical_hash(receipt)
    return receipt


def render_md(receipt: dict[str, Any]) -> str:
    lane_a = receipt["lane_cycles"]["lane_a_latest_cycle"]
    lane_b = receipt["lane_cycles"]["lane_b_latest_cycle"]
    lane_a_text = str(lane_a) if lane_a is not None else r"\varnothing"
    lane_b_text = str(lane_b) if lane_b is not None else r"\varnothing"
    return "\n".join([
        "# SYSTEM_STATE_BARCODE_RECEIPT_v0_1",
        "",
        r"\[",
        r"\operatorname{Barcode}(\mathcal S_{\rm PIE})=\operatorname{Hash}(\operatorname{Canonical}(\mathcal S_{\rm PIE}))",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{LaneA}}={lane_a_text},\qquad \operatorname{{LaneB}}={lane_b_text}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{Token}}={receipt['state_barcode']['grouped_hex']}",
        r"\]",
        "",
        "- `verdict`: `" + receipt["verdict"] + "`",
        "- `git branch`: `" + str(receipt["git"]["branch"]) + "`",
        "- `git commit`: `" + str(receipt["git"]["commit"]) + "`",
        "- `dirty`: `" + str(receipt["git"]["dirty"]) + "`",
        "- `reason`: " + receipt["reason"],
    ])


def main() -> None:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    stamp = stamp_now()
    receipt = build_receipt()
    bits = "".join(f"{int(char, 16):04b}" for char in receipt["state_barcode"]["canonical_hash"])
    write_json(JSON_OUT, receipt)
    write_text(MD_OUT, render_md(receipt))
    write_text(TXT_OUT, receipt["state_barcode"]["grouped_hex"])
    write_text(ASCII_OUT, "\n".join(receipt["state_barcode"]["ascii_rows"]))
    write_text(SVG_OUT, build_svg_barcode(bits, receipt["state_barcode"]["grouped_hex"]))
    write_json(archive_copy(JSON_OUT, stamp), receipt)
    write_text(archive_copy(MD_OUT, stamp), render_md(receipt))
    write_text(archive_copy(TXT_OUT, stamp), receipt["state_barcode"]["grouped_hex"])
    write_text(archive_copy(ASCII_OUT, stamp), "\n".join(receipt["state_barcode"]["ascii_rows"]))
    write_text(archive_copy(SVG_OUT, stamp), build_svg_barcode(bits, receipt["state_barcode"]["grouped_hex"]))
    print(json.dumps(receipt, indent=2, ensure_ascii=True))

if __name__ == "__main__":
    main()

