"""Durable packet work belonging to a continuing gremlin, not its LLM worker.

The manager has its own lock and background jobs.  Callers must not hold the
numeric gremlin lock while generating or continuing a packet.  Worker returns
are immutable receipts; no text supplied by a worker becomes an executable.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from factorio_factory.semantic_packet import PACKET_SCHEMA, RESULT_SCHEMA


STATE_SCHEMA = "pie-gremlin-packet-state-v0.1"


def _encoded(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _copy(value: Any) -> Any:
    return json.loads(_encoded(value))


def _digest(value: Any) -> str:
    return hashlib.sha256(_encoded(value).encode("utf-8")).hexdigest()


class PacketManager:
    """Persist generation, recovery and actual continuation as distinct returns.

    ``operations`` is an explicit caller-owned registry of Python callables.
    Generated operation names are never imported, evaluated or passed to a
    shell.  A crash during an effectful continuation stays ambiguous until an
    external witness resolves it; it is never automatically retried.
    """

    def __init__(self, directory: str | Path, source_root: str | Path, *, identity: str,
                 core: Any = None, operations: Mapping[str, Callable] | None = None,
                 admitted_source_roots: Sequence[str | Path] = (),
                 max_jobs: int = 128, max_candidates: int = 256,
                 max_source_bytes: int = 64_000, max_active_jobs: int = 1) -> None:
        if not isinstance(identity, str) or not identity:
            raise ValueError("continuing gremlin identity required")
        self.directory = Path(directory).resolve()
        self.source_root = Path(source_root).resolve()
        self.roots = (self.source_root, *(Path(p).resolve() for p in admitted_source_roots))
        if not self._inside(self.directory):
            raise ValueError("packet state directory must be under an admitted source root")
        if (not 1 <= max_jobs <= 4096 or not 1 <= max_candidates <= 8192
                or not 1 <= max_source_bytes <= 256_000 or not 1 <= max_active_jobs <= 4):
            raise ValueError("invalid packet storage budgets")
        self.directory.mkdir(parents=True, exist_ok=True)
        self.owner_file = (self.directory / "packet-manager.lock").open("a+b")
        if os.name == "nt":
            import msvcrt
            self.owner_file.seek(0)
            if self.owner_file.read(1) == b"":
                self.owner_file.write(b"0")
                self.owner_file.flush()
            self.owner_file.seek(0)
            msvcrt.locking(self.owner_file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(self.owner_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.receipt_directory = self.directory / "packet-receipts"
        self.receipt_directory.mkdir(exist_ok=True)
        if core is None:
            from .. import recoverable_understanding as core
        self.core = core
        self.operations = dict(operations or {})
        if any(not isinstance(k, str) or not callable(v) for k, v in self.operations.items()):
            raise ValueError("operations must be caller-resolved named callables")
        self.max_jobs, self.max_candidates = max_jobs, max_candidates
        self.max_active_jobs = max_active_jobs
        self.max_source_bytes = max_source_bytes
        self.lock = threading.RLock()
        self.threads: dict[str, threading.Thread] = {}
        self.closed = False
        self.db = sqlite3.connect(self.directory / "semantic-packets.sqlite3", check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1),payload TEXT,sha TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS receipts(seq INTEGER PRIMARY KEY,at REAL,kind TEXT,payload TEXT)")
        row = self.db.execute("SELECT payload,sha FROM state WHERE id=1").fetchone()
        if row:
            if hashlib.sha256(row[0].encode("utf-8")).hexdigest() != row[1]:
                raise ValueError("packet state integrity mismatch")
            self.state = json.loads(row[0])
            if (self.state.get("schema") != STATE_SCHEMA or self.state.get("identity") != identity
                    or self.state.get("source_roots") != [str(p) for p in self.roots]):
                raise ValueError("packet state identity/schema/source roots changed; explicit migration required")
            for job in self.state["jobs"].values():
                if job["status"] in {"QUEUED", "GENERATING"}:
                    job.update(status="INTERRUPTED", interruption="process restarted; current generation grant must be rebound")
            for continuation in self.state["continuations"].values():
                if continuation["status"] == "RUNNING":
                    continuation.update(status="INTERRUPTED", ambiguity="actual operation return unavailable; no automatic retry")
            self.state["restarts"] += 1
        else:
            self.state = {"schema": STATE_SCHEMA, "identity": identity,
                "source_roots": [str(p) for p in self.roots], "revision": 0, "restarts": 0,
                "activity_window": None, "tasks": {}, "jobs": {}, "candidates": {}, "continuations": {}}
        self._save("manager_open", {"identity": identity, "restarts": self.state["restarts"]})

    def _inside(self, path: Path) -> bool:
        return any(path == root or root in path.parents for root in self.roots)

    def _read(self, path: str) -> bytes:
        resolved = Path(path).resolve(strict=True)
        if not self._inside(resolved):
            raise ValueError("source is outside explicitly admitted roots")
        # Receipts have their own bounded return envelope rather than the smaller
        # source-text prompt budget.
        limit = 1_000_000 if self.receipt_directory in resolved.parents else self.max_source_bytes
        if resolved.stat().st_size > limit:
            raise ValueError("source exceeds its admitted byte envelope")
        with resolved.open("rb") as source:
            raw = source.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("source grew beyond its admitted byte envelope")
        return raw

    def _save(self, kind: str, payload: Any) -> None:
        if self.closed:
            raise RuntimeError("packet manager closed")
        self.state["revision"] += 1
        body = _encoded(self.state)
        self.db.execute("INSERT OR REPLACE INTO state VALUES(1,?,?)",
                        (body, hashlib.sha256(body.encode("utf-8")).hexdigest()))
        self.db.execute("INSERT INTO receipts(at,kind,payload) VALUES(?,?,?)", (time.time(), kind, _encoded(payload)))
        self.db.commit()

    def record_activity(self, window: Mapping[str, Any]) -> None:
        """Record caller-measured observations; never integrate missing wall time."""
        value = _copy(window)
        if not isinstance(value.get("window_id"), str) or not value["window_id"]:
            raise ValueError("actual activity window_id required")
        for key in ("started_at", "ended_at"):
            if not isinstance(value.get(key), (int, float)) or not math.isfinite(value[key]):
                raise ValueError("activity needs finite measured start/end times")
        if value["ended_at"] < value["started_at"] or not isinstance(value.get("observations"), list):
            raise ValueError("ordered activity window with actual observation list required")
        if len(_encoded(value).encode("utf-8")) > 64_000:
            raise ValueError("activity window exceeds byte budget")
        with self.lock:
            self.state["activity_window"] = value
            self._save("activity_window", value)

    def bind_task(self, task: Mapping[str, Any], sources: Sequence[Mapping[str, Any]],
                  *, channels: Mapping[str, Any] | None = None) -> int:
        task = _copy(task)
        for name in ("task_id", "role", "family"):
            if not isinstance(task.get(name), str) or not task[name]:
                raise ValueError(f"explicit task {name} required")
        for name in ("required_channels", "allowed_operations"):
            values = task.get(name)
            if (not isinstance(values, list) or any(not isinstance(v, str) or not v for v in values)
                    or len(values) != len(set(values))):
                raise ValueError(f"task {name} must contain unique nonempty names")
        sources = _copy(list(sources))
        if len(sources) > 16:
            raise ValueError("at most sixteen admitted sources per task")
        ids = set()
        for source in sources:
            sid, sha = source.get("source_id"), source.get("sha256")
            if (not isinstance(sid, str) or not sid or sid in ids or not isinstance(sha, str)
                    or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha)):
                raise ValueError("unique source_id and current lowercase SHA256 required")
            if not isinstance(source.get("path"), str) or not Path(source["path"]).is_absolute():
                raise ValueError("an absolute individually admitted source path is required")
            if hashlib.sha256(self._read(source["path"])).hexdigest() != sha:
                raise ValueError("source hash mismatch while binding task")
            ids.add(sid)
        with self.lock:
            previous = self.state["tasks"].get(task["task_id"])
            if (previous and previous["task"] == task and previous["sources"] == sources
                    and previous["channels"] == _copy(channels or {})):
                return previous["revision"]
            if previous is None and len(self.state["tasks"]) >= self.max_jobs:
                raise ValueError("task capacity reached")
            revision = previous["revision"] + 1 if previous else 0
            self.state["tasks"][task["task_id"]] = {"task": task, "sources": sources,
                "channels": _copy(channels or {}), "revision": revision, "bound_at": time.time()}
            self._save("task_binding", self.state["tasks"][task["task_id"]])
            return revision

    def prepare_packet(self, task_id: str, *, parent_candidate_id: str | None = None,
                       max_age_seconds: float = 180.0) -> dict[str, Any]:
        if not 0 < max_age_seconds <= 86400:
            raise ValueError("finite packet applicability age required")
        with self.lock:
            if len(self.state["jobs"]) >= self.max_jobs:
                raise ValueError("packet job capacity reached; preserve existing receipts before archival")
            binding = _copy(self.state["tasks"][task_id])
            window = _copy(self.state["activity_window"])
            if window is None:
                raise ValueError("record an actual activity window before requesting synthesis")
            parent = _copy(self.state["candidates"][parent_candidate_id]["candidate"]) if parent_candidate_id else None
            if parent and parent.get("task", {}).get("task_id") != task_id:
                raise ValueError("parent candidate belongs to a different task")
        text_sources = []
        total = 0
        for source in binding["sources"]:
            raw = self._read(source["path"])
            if hashlib.sha256(raw).hexdigest() != source["sha256"]:
                raise ValueError("source changed before generation packet preparation")
            text = raw.decode("utf-8-sig")
            total += len(raw)
            if total > 96_000:
                raise ValueError("source-text packet budget exceeded; bind a smaller source object")
            text_sources.append({"source_id": source["source_id"], "text": text,
                                 "sha256": source["sha256"], "pointer": source.get("pointer", "")})
        packet = {"schema": PACKET_SCHEMA, "packet_id": "semantic-packet::" + uuid.uuid4().hex,
            "gremlin_identity": self.state["identity"], "task": binding["task"],
            "task_revision": binding["revision"], "sources": binding["sources"],
            "source_text": text_sources, "available_channels": binding["channels"],
            "activity_window": window, "parent_candidate_id": parent_candidate_id,
            "parent_candidate_digest": _digest(parent) if parent is not None else None,
            "previous_candidate": parent, "created_at": time.time(), "max_age_seconds": max_age_seconds,
            "authority": "INPUT_DATA_NOT_EXECUTION_AUTHORIZATION"}
        with self.lock:
            if self.state["tasks"][task_id]["revision"] != binding["revision"]:
                raise ValueError("task rebound while preparing packet")
            self.state["jobs"][packet["packet_id"]] = {"packet": packet, "status": "QUEUED", "attempts": 0}
            self._save("packet_prepared", {"packet_id": packet["packet_id"], "task_id": task_id,
                                          "task_revision": binding["revision"]})
        return _copy(packet)

    def _staleness(self, job: Mapping[str, Any]) -> list[dict[str, Any]]:
        packet = job["packet"]
        task = self.state["tasks"].get(packet["task"]["task_id"])
        reasons = []
        if task is None or task["revision"] != packet["task_revision"]:
            reasons.append({"kind": "TASK_REBOUND", "packet_task_revision": packet["task_revision"]})
        if time.time() - min(packet["created_at"], packet["activity_window"]["ended_at"]) > packet["max_age_seconds"]:
            reasons.append({"kind": "ACTIVITY_WINDOW_EXPIRED", "window_id": packet["activity_window"]["window_id"]})
        for source in packet["sources"]:
            try:
                current = hashlib.sha256(self._read(source["path"])).hexdigest()
                if current != source["sha256"]:
                    reasons.append({"kind": "STALE_SOURCE", "source_id": source["source_id"]})
            except (OSError, ValueError) as error:
                reasons.append({"kind": "UNREADABLE_SOURCE", "source_id": source["source_id"], "reason": str(error)})
        return reasons

    def dispatch(self, packet_id: str, generate: Callable, *, authorization: Mapping[str, Any]) -> dict[str, Any]:
        """Start one bounded worker without holding a numeric activity lock."""
        with self.lock:
            job = self.state["jobs"][packet_id]
            if sum(worker.is_alive() for worker in self.threads.values()) >= self.max_active_jobs:
                raise ValueError("bounded semantic worker capacity is already active")
            if job["status"] not in {"QUEUED", "INTERRUPTED", "LEASE_BUSY"}:
                raise ValueError("packet is already running or returned")
            stale = self._staleness(job)
            if stale:
                job.update(status="STALE", staleness=stale)
                self._save("packet_stale", {"packet_id": packet_id, "reasons": stale})
                return _copy(job)
            # This invocation grant is never saved as an executable restart grant.
            if (authorization.get("generation_authorized") is not True
                    or authorization.get("packet_id") != packet_id
                    or not isinstance(authorization.get("request_id"), str) or not authorization["request_id"]):
                raise ValueError("current packet-bound generation grant required")
            expiry = authorization.get("expires_at")
            if expiry is not None and (isinstance(expiry, bool) or not isinstance(expiry, (int, float))
                                       or not math.isfinite(expiry) or expiry <= time.time()):
                raise ValueError("generation grant expired or invalid")
            packet, grant = _copy(job["packet"]), _copy(authorization)
            job.update(status="GENERATING", attempts=job["attempts"] + 1)
            self._save("packet_dispatched", {"packet_id": packet_id, "attempt": job["attempts"],
                                            "request_id": grant["request_id"]})

            def work():
                try:
                    result = generate(packet, authorization=grant)
                    if not isinstance(result, Mapping):
                        result = {"packet_id": packet_id, "status": "INVALID_RETURN", "candidate": None,
                                  "returned_type": type(result).__name__}
                except Exception as exc:
                    result = {"packet_id": packet_id, "status": "TRANSPORT_ERROR", "candidate": None,
                              "error": {"type": type(exc).__name__, "message": str(exc)}}
                try:
                    self.receive(packet_id, result)
                except Exception as exc:
                    with self.lock:
                        self.state["jobs"][packet_id].update(status="RECEIVE_ERROR",
                            error={"type": type(exc).__name__, "message": str(exc)})
                        self._save("worker_receipt_error", {"packet_id": packet_id,
                            "error": self.state["jobs"][packet_id]["error"]})

            worker = threading.Thread(target=work, name="gremlin-semantic-packet", daemon=True)
            self.threads[packet_id] = worker
            worker.start()
            return _copy(job)

    def receive(self, packet_id: str, result: Mapping[str, Any]) -> dict[str, Any]:
        result = _copy(result)
        if result.get("packet_id") != packet_id:
            raise ValueError("worker returned a different packet identity")
        body = _encoded(result).encode("utf-8")
        if len(body) > 1_000_000:
            raise ValueError("worker return exceeds durable receipt envelope")
        sha = hashlib.sha256(body).hexdigest()
        with self.lock:
            job = self.state["jobs"][packet_id]
            if job.get("receipt_sha256") == sha:
                return _copy(job)
            if job.get("receipt_sha256") and job["status"] != "LEASE_BUSY":
                raise ValueError("conflicting second worker return; original receipt retained")
            path = self.receipt_directory / (sha + ".json")
            try:
                with path.open("xb") as output:
                    output.write(body)
                    output.flush()
                    os.fsync(output.fileno())
            except FileExistsError:
                if path.read_bytes() != body:
                    raise ValueError("immutable receipt collision")
            source = {"source_id": "worker-receipt::" + sha, "path": str(path), "sha256": sha}
            stale = self._staleness(job)
            job.update(status="STALE" if stale else str(result.get("status") or "INVALID_RETURN"),
                receipt_sha256=sha, receipt_source=source, staleness=stale,
                received_at=time.time(), worker_identity=result.get("worker_identity"))
            raw = result.get("candidate")
            candidate_return = (result.get("schema") == RESULT_SCHEMA and result.get("status") == "CANDIDATE"
                                and result.get("generation_invoked") is True)
            if isinstance(raw, dict) and not candidate_return:
                job["status"] = "INVALID_RETURN"
            if isinstance(raw, dict) and candidate_return:
                if len(self.state["candidates"]) >= self.max_candidates:
                    job["status"] = "CANDIDATE_CAPACITY_REACHED"
                else:
                    candidate = _copy(raw)
                    # Add only host-measured provenance, never missing semantic
                    # task/channel/claim fields. Raw output remains immutable.
                    if isinstance(candidate.get("sources"), list):
                        candidate["sources"].append(source)
                        candidate["producer"] = {**(candidate.get("producer") if isinstance(candidate.get("producer"), dict) else {}),
                            "kind": "semantic_candidate", "receipt_source_id": source["source_id"]}
                    admitted = {row["source_id"]: row for row in job["packet"]["sources"]}
                    unadmitted = (not isinstance(raw.get("sources"), list)
                        or len(raw["sources"]) != len(admitted) or any(
                        not isinstance(row, dict) or admitted.get(row.get("source_id")) != row
                        for row in raw.get("sources", [])))
                    parent = job["packet"]["previous_candidate"]
                    lineage_mismatch = (raw.get("feedback", []) != (parent.get("feedback", []) if parent else [])
                        or raw.get("revision", 0) != (parent.get("revision", 0) + 1 if parent else 0)
                        or bool(parent and raw.get("parent_digest") != job["packet"]["parent_candidate_digest"]))
                    if raw.get("task") != job["packet"]["task"] or unadmitted or lineage_mismatch:
                        validation = {"status": "INVALID", "passed": False,
                            "semantic_claims_verified": False, "issues": [{"code": "PACKET_ADMISSION_MISMATCH",
                            "detail": "Generated task/source bindings and retained parent feedback must match this admitted packet"}]}
                    else:
                        validation = self.core.validate_candidate(candidate, source_loader=self._read)
                    cid = "understanding::" + _digest(candidate)
                    self.state["candidates"][cid] = {"candidate": candidate, "packet_id": packet_id,
                        "validation": _copy(validation), "staleness": stale, "received_at": time.time(),
                        "parent_candidate_id": job["packet"]["parent_candidate_id"], "receipt_source": source}
                    job["candidate_id"] = cid
                    if not validation.get("passed") and not stale:
                        job["status"] = "INVALID_CANDIDATE"
            self._save("worker_return", {"packet_id": packet_id, "receipt_source": source,
                                         "status": job["status"], "candidate_id": job.get("candidate_id")})
            return _copy(job)

    def continue_candidate(self, candidate_id: str, receiver: Mapping[str, Any],
                           *, feedback: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
        if not isinstance(receiver, Mapping):
            with self.lock:
                result = {"status": "INVALID_RECEIVER", "passed": False, "executed": False}
                self._save("continuation_obstruction", {"candidate_id": candidate_id, **result})
                return result
        receiver = _copy(receiver)
        with self.lock:
            def blocked(status):
                result = {"status": status, "passed": False, "executed": False}
                self._save("continuation_obstruction", {"candidate_id": candidate_id, "receiver": receiver, **result})
                return result

            record = self.state["candidates"][candidate_id]
            job = self.state["jobs"][record["packet_id"]]
            stale = self._staleness(job)
            if stale:
                record["staleness"] = stale
                self._save("continuation_stale", {"candidate_id": candidate_id, "reasons": stale})
                return {"status": "STALE_PACKET", "passed": False, "executed": False, "issues": stale}
            if not record["validation"].get("passed"):
                return blocked("INVALID_CANDIDATE")
            operation_name = receiver.get("operation")
            if not isinstance(operation_name, str):
                return blocked("INVALID_OPERATION_NAME")
            operation = self.operations.get(operation_name)
            if operation is None:
                return blocked("OPERATION_NOT_BOUND")
            authorization = receiver.get("authorization") or {}
            if (not isinstance(authorization, dict) or authorization.get("source") != "CURRENT_REQUEST"
                    or authorization.get("task_id") != receiver.get("task_id")
                    or authorization.get("operation") != receiver.get("operation")
                    or not authorization.get("grant_id")):
                return blocked("CURRENT_AUTHORIZATION_REQUIRED")
            if (not isinstance(feedback, (list, tuple))
                    or any(not isinstance(row, Mapping) for row in feedback)):
                return blocked("INVALID_FEEDBACK")
            continuation_id = "continuation::" + _digest({"candidate_id": candidate_id,
                "task_id": receiver.get("task_id"), "operation": receiver.get("operation"),
                "grant_id": authorization["grant_id"]})
            previous = self.state["continuations"].get(continuation_id)
            if previous:
                if previous["receiver"] != receiver:
                    return blocked("GRANT_REBINDING_CONFLICT")
                return _copy(previous)
            if (len(self.state["candidates"]) >= self.max_candidates
                    or len(self.state["continuations"]) >= self.max_jobs):
                return blocked("CONTINUATION_CAPACITY_REACHED")
            candidate = _copy(record["candidate"])
            self.state["continuations"][continuation_id] = {"status": "RUNNING", "candidate_id": candidate_id,
                "receiver": receiver, "started_at": time.time(), "current_authorization_inherited": False}
            self._save("continuation_started", self.state["continuations"][continuation_id])
        # Neither the manager lock nor the numeric gremlin lock spans an actual
        # receiving operation. The core observes this callable's real return.
        try:
            result = self.core.continue_recovery(candidate, receiver, operation, source_loader=self._read)
        except Exception as exc:
            with self.lock:
                entry = self.state["continuations"][continuation_id]
                entry.update(status="INTERRUPTED", ambiguity="receiving operation may have started; no automatic retry",
                             error={"type": type(exc).__name__, "message": str(exc)})
                self._save("continuation_interrupted", entry)
                return _copy(entry)
        successor = None
        successor_error = None
        try:
            # Keep the core's in-process observation token until this call.
            successor = self.core.build_successor(candidate, result.get("recovery") or {}, result, feedback=feedback)
        except Exception as exc:
            successor_error = {"type": type(exc).__name__, "message": str(exc)}
        with self.lock:
            entry = self.state["continuations"][continuation_id]
            entry.update(status="RETURNED", result=_copy(result), finished_at=time.time())
            if successor is not None:
                sid = "understanding::" + _digest(successor)
                validation = self.core.validate_candidate(successor, source_loader=self._read)
                self.state["candidates"][sid] = {"candidate": _copy(successor), "packet_id": record["packet_id"],
                    "validation": _copy(validation), "staleness": self._staleness(job),
                    "received_at": time.time(), "parent_candidate_id": candidate_id,
                    "receipt_source": record["receipt_source"]}
                entry["successor_candidate_id"] = sid
            if successor_error:
                entry["successor_error"] = successor_error
            self._save("continuation_returned", entry)
            return _copy(entry)

    def wait(self, packet_id: str, timeout: float = 0.0) -> dict[str, Any]:
        if not 0 <= timeout <= 60:
            raise ValueError("bounded wait must be between zero and sixty seconds")
        worker = self.threads.get(packet_id)
        if worker:
            worker.join(timeout)
        with self.lock:
            return _copy(self.state["jobs"][packet_id])

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            return _copy(self.state)

    def close(self) -> None:
        with self.lock:
            if any(thread.is_alive() for thread in self.threads.values()):
                raise RuntimeError("semantic workers are still running; retain manager ownership until their returns")
            if any(row["status"] == "RUNNING" for row in self.state["continuations"].values()):
                raise RuntimeError("a receiving operation is still running")
            if not self.closed:
                self._save("manager_close", {"identity": self.state["identity"]})
                self.closed = True
                self.db.close()
                self.owner_file.close()
