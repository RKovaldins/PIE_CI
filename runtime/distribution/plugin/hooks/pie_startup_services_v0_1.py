"""Resume explicitly configured local services after the PIE backend starts."""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


def protect_secret(value: bytes, *, decrypt: bool = False) -> bytes:
    """Windows current-user DPAPI; no plaintext secret file is created."""
    if os.name != "nt":
        raise OSError("PIE startup credential storage requires Windows DPAPI")

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]

    buffer = (ctypes.c_ubyte * len(value)).from_buffer_copy(value)
    incoming, outgoing = Blob(len(value), buffer), Blob()
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    if decrypt:
        function = crypt.CryptUnprotectData
        description = None
    else:
        function = crypt.CryptProtectData
        description = "PIE tunnel runtime credential"
    function.restype = wintypes.BOOL
    function.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p if decrypt else wintypes.LPCWSTR,
                         ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                         wintypes.DWORD, ctypes.POINTER(Blob)]
    if not function(ctypes.byref(incoming), description, None, None, None, 1, ctypes.byref(outgoing)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(outgoing.data, outgoing.size)
    finally:
        kernel.LocalFree(outgoing.data)


def read_json(url: str, timeout: float = 3) -> dict:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1":
        raise ValueError("service health must use an explicit loopback HTTP URL")
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.load(response)


def _creation_flags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)


def _gremlin_health(config: dict) -> dict | None:
    try:
        live = read_json(config["health_url"])
    except (OSError, urllib.error.URLError):
        return None
    saved = json.loads((Path(config["state_directory"]) / "service.json").read_text(encoding="utf-8"))
    if not live.get("identity") or (live.get("identity"), live.get("pid")) != (saved.get("identity"), saved.get("pid")):
        raise ValueError("gremlin endpoint does not match this saved resident")
    if Path(saved["source_root"]).resolve() != Path(config["source_root"]).resolve():
        raise ValueError("gremlin resident belongs to another source root")
    if live.get("error"):
        raise RuntimeError("gremlin resident reports a fault; inspect its saved runtime state")
    return {key: live.get(key) for key in ("identity", "pid", "generation")}


def ensure_gremlin(config: dict, log_directory: Path) -> dict:
    live = _gremlin_health(config)
    if live:
        return {"state": "READY", "action": "REUSED", **live}
    with (log_directory / "gremlin.stdout.log").open("ab") as out, (log_directory / "gremlin.stderr.log").open("ab") as err:
        process = subprocess.Popen(config["command"], stdin=subprocess.DEVNULL, stdout=out,
                                   stderr=err, cwd=config["source_root"],
                                   creationflags=_creation_flags(), close_fds=True)
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        live = _gremlin_health(config)
        if live:
            return {"state": "READY", "action": "STARTED", **live}
        if process.poll() is not None:
            raise RuntimeError(f"gremlin start exited with code {process.returncode}; inspect startup/gremlin.stderr.log")
        time.sleep(0.25)
    raise TimeoutError("gremlin is still starting; no second process was launched")


def _tunnel_status(config: dict) -> dict:
    result = subprocess.run([config["client"], "runtimes", "status", config["alias"], "--json"],
                            capture_output=True, text=True, encoding="utf-8", timeout=15,
                            creationflags=_creation_flags())
    if result.returncode:
        raise RuntimeError("native tunnel status failed")
    status = json.loads(result.stdout)
    process = status.get("process") or {}
    if process.get("tunnel_id") and process["tunnel_id"] != config["tunnel_id"]:
        raise ValueError("named tunnel alias belongs to a different tunnel")
    if process.get("config_path") and Path(process["config_path"]).resolve() != Path(config["profile_directory"], config["profile"] + ".yaml").resolve():
        raise ValueError("named tunnel alias belongs to a different profile")
    return status


def _tunnel_readout(status: dict, action: str) -> dict:
    local = status.get("local") or {}
    return {"state": str(status.get("runtime_state") or local.get("runtime_state") or "unknown").upper(),
            "action": action, "pid": (status.get("process") or {}).get("pid"),
            "healthy": bool(status.get("healthy")),
            "poll_health": status.get("control_plane_poll_health")}


def ensure_tunnel(config: dict) -> dict:
    status = _tunnel_status(config)
    if (status.get("local") or {}).get("process_running") or status.get("process_running"):
        return _tunnel_readout(status, "REUSED")
    secret_path = Path(config["credential_file"])
    environment = os.environ.copy()
    environment["CONTROL_PLANE_API_KEY"] = protect_secret(secret_path.read_bytes(), decrypt=True).decode("utf-8")
    environment.pop("OPENAI_ADMIN_KEY", None)
    command = [config["client"], "runtimes", "connect", "--alias", config["alias"],
               "--tunnel-id", config["tunnel_id"], "--profile", config["profile"],
               "--profile-dir", config["profile_directory"], "--runtime-api-key", "env:CONTROL_PLANE_API_KEY",
               "--mcp-command", subprocess.list2cmdline(config["mcp_command"]), "--json"]
    try:
        result = subprocess.run(command, env=environment, capture_output=True, text=True,
                                encoding="utf-8", timeout=90, creationflags=_creation_flags())
    finally:
        environment.pop("CONTROL_PLANE_API_KEY", None)
    if result.returncode:
        # Native output is intentionally not copied into receipts: it can contain operator tokens.
        raise RuntimeError(f"native tunnel connect exited {result.returncode}; inspect the native runtime log")
    return _tunnel_readout(_tunnel_status(config), "STARTED")


def ensure_services(plugin_data: Path) -> dict:
    config_path = plugin_data / "startup-services.json"
    if not config_path.is_file():
        return {"state": "NOT_CONFIGURED"}
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("schema") != "pie-codex-startup-services-v0.1":
        raise ValueError("unsupported startup services configuration")
    directory = plugin_data / "startup"
    directory.mkdir(parents=True, exist_ok=True)
    lock = (directory / "startup.lock").open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            if not lock.read(1):
                lock.write(b"\0")
                lock.flush()
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                return {"state": "ALREADY_ENSURING"}
        result = {"state": "READY", "checked_at": time.time(), "services": {}}
        for name, runner in (("gremlin", lambda value: ensure_gremlin(value, directory)), ("tunnel", ensure_tunnel)):
            if not config.get(name, {}).get("enabled", False):
                result["services"][name] = {"state": "DISABLED"}
                continue
            try:
                value = runner(config[name])
                result["services"][name] = value
                if value["state"] != "READY":
                    result["state"] = "DEGRADED"
            except Exception as error:
                result["state"] = "DEGRADED"
                result["services"][name] = {"state": "ERROR", "error_type": type(error).__name__, "error": str(error)}
        temporary = directory / "last-result.tmp"
        temporary.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        temporary.replace(directory / "last-result.json")
        return result
    finally:
        lock.close()


def kick_startup(plugin_root: Path, plugin_data: Path, python: str) -> bool:
    """Keep SessionStart bounded while the native tunnel performs network startup."""
    if not (plugin_data / "startup-services.json").is_file():
        return False
    directory = plugin_data / "startup"
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "supervisor.log").open("ab") as log:
        subprocess.Popen([python, "-u", str(plugin_root / "hooks/pie_startup_services_v0_1.py"),
                          "--plugin-data", str(plugin_data)], stdin=subprocess.DEVNULL,
                         stdout=log, stderr=log, cwd=str(plugin_root),
                         creationflags=_creation_flags(), close_fds=True)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin-data", required=True, type=Path)
    args = parser.parse_args()
    result = ensure_services(args.plugin_data)
    print(json.dumps(result))
    return 1 if result["state"] == "DEGRADED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
