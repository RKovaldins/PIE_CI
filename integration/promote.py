"""Trusted source admission and fast-forward publication; never execute candidate code."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.source_admission import admit, canonical, file_ref, git, HEX


def authorize(request, policy, repo, out):
    result = admit(request, policy, repo=repo)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    (out / "LOCAL_RECEIPT.json").write_bytes(canonical(result))
    # Public data contains no host paths, state, prompts or credentials.
    grant = {k: result[k] for k in ("schema", "status", "repository", "base_revision",
                                   "candidate_revision", "candidate_tree", "claim_scope")}
    grant["evidence_sha256"] = {key: result[key]["sha256"] for key in ("artifact", "verification", "core_update")}
    (out / "GRANT.json").write_bytes(canonical(grant))
    return grant


def publish(grant, repo, repository, branch="main", remote="origin"):
    if (grant.get("schema") != "pie-source-admission-result-v0.1" or grant.get("status") != "SOURCE_ADMITTED"
            or grant.get("repository") != repository or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository)):
        raise ValueError("TRUSTED_SOURCE_GRANT_REQUIRED")
    base, candidate, tree = [grant.get(k, "") for k in ("base_revision", "candidate_revision", "candidate_tree")]
    if not all(HEX.fullmatch(v) for v in (base, candidate, tree)):
        raise ValueError("EXACT_PUBLICATION_IDENTITIES_REQUIRED")
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", branch) or ".." in branch or not re.fullmatch(r"[A-Za-z0-9_-]+", remote):
        raise ValueError("BIND_PUBLICATION_DESTINATION")
    address = git(repo, "remote", "get-url", remote).removesuffix(".git")
    if address not in {"https://github.com/" + repository, "git@github.com:" + repository}:
        raise ValueError("WRONG_PUBLICATION_REMOTE")
    actual = git(repo, "ls-remote", remote, "refs/heads/" + branch).split()
    if not actual or actual[0] != base:
        raise ValueError("AUTHOR_HEAD_ADVANCED_REVALIDATION_REQUIRED")
    git(repo, "fetch", "--no-tags", remote, candidate)
    if git(repo, "rev-parse", candidate + "^{tree}") != tree:
        raise ValueError("CANDIDATE_TREE_MISMATCH")
    git(repo, "merge-base", "--is-ancestor", base, candidate)
    # No force, no branch-rule bypass and no evaluation of candidate workflows.
    git(repo, "push", remote, candidate + ":refs/heads/" + branch)
    observed = git(repo, "ls-remote", remote, "refs/heads/" + branch).split()[0]
    if observed != candidate:
        raise ValueError("PUBLICATION_RETURN_UNCONFIRMED")
    return {"status": "SOURCE_PUBLISHED", "repository": repository, "revision": observed,
            "grant_sha256": __import__("hashlib").sha256(canonical(grant)).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    auth = sub.add_parser("authorize")
    auth.add_argument("--request", type=Path, required=True)
    auth.add_argument("--policy", type=Path, required=True)
    auth.add_argument("--repo", type=Path, required=True)
    auth.add_argument("--out", type=Path, required=True)
    pub = sub.add_parser("publish")
    pub.add_argument("--grant", type=Path, required=True)
    pub.add_argument("--repo", type=Path, required=True)
    pub.add_argument("--repository", required=True)
    pub.add_argument("--branch", default="main")
    args = parser.parse_args()
    read = lambda p: json.loads(p.read_text(encoding="utf-8-sig"))
    if args.operation == "authorize":
        result = authorize(read(args.request), read(args.policy), args.repo, args.out)
    else:
        result = publish(read(args.grant), args.repo, args.repository, args.branch)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
