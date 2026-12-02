"""Repository-owned authority and append-only records of its investigation."""
import hashlib
import json
from pathlib import Path
import re

STAGES = {"test", "experiment", "build", "pr_preparation", "review", "publication", "observation"}


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()


def ref(path):
    path = Path(path).resolve(strict=True)
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def check_authority(authority):
    if not isinstance(authority, dict) or authority.get("schema") != "pie-original-repo-authority-v0.1":
        raise ValueError("BIND_ORIGINAL_AUTHOR_REPOSITORY")
    if not isinstance(authority.get("repository_id"), int) or isinstance(authority["repository_id"], bool):
        raise ValueError("BIND_ORIGINAL_REPOSITORY_ID")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", authority.get("repository", "")):
        raise ValueError("BIND_ORIGINAL_REPOSITORY_NAME")
    if not re.fullmatch(r"[0-9a-f]{40}", authority.get("revision", "")) or not authority.get("branch"):
        raise ValueError("BIND_LATEST_OBSERVED_AUTHOR_REVISION")
    if authority.get("source") not in {"GITHUB_API_CURRENT_HEAD", "CONTROLLED_LOCAL_FIXTURE"}:
        raise ValueError("BIND_AUTHORITY_OBSERVATION_SOURCE")
    return authority


def record(directory, authority, stage, artifacts, *, question, parents=()):
    """Records are evidence descendants; none can replace repository authority."""
    check_authority(authority)
    if stage not in STAGES or not question or not artifacts:
        raise ValueError("BIND_STAGE_QUESTION_AND_ACTUAL_ARTIFACTS")
    for binding in [*artifacts, *parents]:
        if ref(binding["path"]) != binding:
            raise ValueError("STALE_INVESTIGATION_ARTIFACT")
    entry = {"schema": "pie-repository-pile-record-v0.1", "authority": authority,
             "stage": stage, "question": question, "artifacts": list(artifacts), "parents": list(parents)}
    data = canonical(entry)
    key = hashlib.sha256(data).hexdigest()
    path = Path(directory) / (key + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError("PILE_RECORD_CONFLICT")
    return ref(path)


def publication_ready(authority, refreshed):
    check_authority(authority)
    check_authority(refreshed)
    return all(authority[k] == refreshed[k] for k in ("repository_id", "repository", "branch", "revision"))
