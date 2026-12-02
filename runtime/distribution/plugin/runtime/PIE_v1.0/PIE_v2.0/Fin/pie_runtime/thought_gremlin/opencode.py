"""Source-bound native OpenCode executor. No prompt or generation endpoint exists here."""
from pathlib import Path
import base64
import hashlib
import json
import os
import subprocess
import time
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen


def sha(data):
    return hashlib.sha256(data).hexdigest()


def bound(ref):
    path = Path(ref["path"]).resolve(strict=True)
    if sha(path.read_bytes()) != ref["sha256"]:
        raise ValueError("source binding changed: " + str(path))
    return path


def confined(root, target):
    root = Path(root).resolve(strict=True)
    result = (root / target).resolve()
    if result == root or not result.is_relative_to(root):
        raise ValueError("operation target escapes owned task directory")
    return result


class OpenCode:
    """Allowlist is checked against the running version's recovered OpenAPI schema.

    A private profile keeps the existing user's OpenCode service untouched. File
    writes need an additional containment check: OpenCode itself allows absolute
    paths outside its current location. Shell commands are NOT accepted as prose;
    callers supply already admitted, source-bound argument vectors.
    """
    OPERATIONS = {
        "location.get": ("get", "/api/location"),
        "fs.read": ("get", "/api/fs/read/*"),
        "experimental.fs.write": ("post", "/api/experimental/fs/write"),
        "shell.create": ("post", "/api/shell"),
        "shell.get": ("get", "/api/shell/{id}"),
        "shell.output": ("get", "/api/shell/{id}/output"),
    }

    def __init__(self, binding, directory, journal):
        self.binding = json.loads(bound(binding).read_text(encoding="utf-8"))
        self.root = Path(directory).resolve(strict=True)
        self.journal = Path(journal)
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        schema = json.loads(bound(self.binding["openapi"]).read_text(encoding="utf-8"))
        for name, (method, path) in self.OPERATIONS.items():
            if schema["paths"][path][method]["operationId"] != name:
                raise ValueError("OpenCode API operation binding mismatch: " + name)
        self.executable = bound(self.binding["executable"])
        self.profile = Path(self.binding["profile_root"]).resolve(strict=True)
        self.state_path = Path(self.binding["credential_state"]).resolve()
        if not self.state_path.is_relative_to(self.profile):
            raise ValueError("credential state outside owned profile")
        self._ready = False

    def record(self, entry):
        with self.journal.open("a", encoding="utf-8") as out:
            out.write(json.dumps({"at":time.time(), **entry}, sort_keys=True) + "\n")
            out.flush()
            os.fsync(out.fileno())

    def credentials(self):
        state = json.loads(self.state_path.read_text(encoding="utf-8"))
        url = urlsplit(state["url"])
        if url.scheme != "http" or url.hostname != "127.0.0.1" or url.path or url.query or url.username:
            raise ValueError("owned OpenCode endpoint must be loopback")
        return state

    def _request(self, name, *, body=None, query=None, resource=None):
        if name not in self.OPERATIONS:
            raise ValueError("OpenCode operation is not admitted: " + name)
        method, path = self.OPERATIONS[name]
        if resource is not None:
            path = path.replace("{id}", quote(resource, safe="")).replace("*", quote(resource, safe="/"))
        params = {"location[directory]":str(self.root), **(query or {})}
        state = self.credentials()
        url = state["url"] + path + "?" + urlencode(params)
        auth = base64.b64encode(("opencode:" + state["password"]).encode()).decode()
        raw = body if isinstance(body, bytes) else json.dumps(body).encode() if body is not None else None
        headers = {"Authorization":"Basic " + auth}
        if raw is not None:
            headers["Content-Type"] = "application/octet-stream" if isinstance(body, bytes) else "application/json"
        request = {"operation":name, "method":method, "path":path, "query":params,
                   "body_sha256":sha(raw) if raw is not None else None, "executor_id":state["id"]}
        self.record({"event":"api_request", **request})
        with urlopen(Request(url, data=raw, headers=headers, method=method.upper()), timeout=8) as response:
            result = response.read(2_000_001)
            if len(result) > 2_000_000:
                raise ValueError("OpenCode return exceeds admitted aperture")
            value = result if name == "fs.read" else json.loads(result)
        self.record({"event":"api_return", "operation":name, "executor_id":state["id"],
                     "body_sha256":sha(result), "value":value if not isinstance(value, bytes) else {"bytes":len(value)}})
        return value

    def ensure(self):
        if self._ready:
            return
        try:
            value = self._request("location.get")
        except (OSError, ValueError):
            env = os.environ.copy()
            for key, folder in [("XDG_DATA_HOME","data"),("XDG_CONFIG_HOME","config"),
                                ("XDG_CACHE_HOME","cache"),("XDG_STATE_HOME","state")]:
                env[key] = str(self.profile / folder)
            for key in list(env):
                if key.endswith("_API_KEY") or key in ("OPENAI_ACCESS_TOKEN","ANTHROPIC_AUTH_TOKEN"):
                    env.pop(key)
            # CLI starts only this configured managed service; no session/model call.
            run = subprocess.run([str(self.executable),"api","GET","/openapi.json"],
                                 cwd=self.root, env=env, capture_output=True, timeout=60)
            if run.returncode:
                raise RuntimeError("owned OpenCode service startup failed (exit %s)" % run.returncode)
            schema = json.loads(run.stdout)
            expected = json.loads(bound(self.binding["openapi"]).read_text(encoding="utf-8"))
            if schema != expected:
                raise ValueError("restarted OpenCode schema changed; rebind explicitly")
            value = self._request("location.get")
        if Path(value["directory"]).resolve() != self.root:
            raise ValueError("OpenCode resolved another workspace")
        self._ready = True

    def read(self, relative):
        target = confined(self.root, relative)
        self.ensure()
        return self._request("fs.read", resource=target.relative_to(self.root).as_posix())

    def write(self, relative, content):
        target = confined(self.root, relative)
        self.ensure()
        result = self._request("experimental.fs.write", body=content, query={"path":str(target)})
        if Path(result["data"]["path"]).resolve() != target:
            raise ValueError("OpenCode wrote another path")
        return result

    def launch(self, argv, operation_id, *, timeout=30000):
        self.ensure()
        # The outer shell is fixed to PowerShell even when OpenCode selects cmd.
        # EncodedCommand prevents two shells interpreting paths or argument text.
        literal = lambda arg: "'" + str(arg).replace("'", "''") + "'"
        script = "& " + " ".join(map(literal, argv)) + "; exit $LASTEXITCODE"
        encoded = base64.b64encode(script.encode("utf-16-le")).decode()
        command = "powershell.exe -NoProfile -NonInteractive -EncodedCommand " + encoded
        return self._request("shell.create", body={"command":command,"cwd":str(self.root),
            "timeout":timeout,"metadata":{"pie_operation":operation_id,"no_model":True}})["data"]

    def job(self, job_id):
        self.ensure()
        info = self._request("shell.get", resource=job_id)["data"]
        if Path(info["cwd"]).resolve() != self.root:
            raise ValueError("job belongs to another workspace")
        return info

    def output(self, job_id):
        return self._request("shell.output", resource=job_id, query={"limit":"100000"})["data"]
