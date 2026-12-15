"""TellMesh lease:// adapter delegating change-lease lifecycle to tellmesh/urilease."""

from __future__ import annotations

import argparse
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_MAX_RESPONSE_BYTES = 1048576


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("redirects forbidden on TellMesh lease:// requests")


def validate_loopback_endpoint(endpoint: str) -> str:
    parsed = urllib.parse.urlparse(endpoint)
    if parsed.scheme != "http" or parsed.hostname not in _LOOPBACK_HOSTS or parsed.port is None:
        raise ValueError("only loopback http://127.0.0.1|localhost:<port>/uri/call endpoints allowed")
    path = parsed.path or "/uri/call"
    if path != "/uri/call":
        raise ValueError("TellMesh URI endpoint path must be /uri/call")
    return f"{parsed.scheme}://{parsed.netloc}{path}"


def split_repo(repository: str) -> tuple[str, str]:
    parts = repository.split("/")
    if len(parts) != 2 or not all(_SEGMENT_RE.fullmatch(p) and p not in {".", ".."} for p in parts):
        raise ValueError(f"invalid owner/repo slug: {repository!r}")
    return parts[0], parts[1]


def lease_uri(repository: str, ticket: str, kind: str, operation: str) -> str:
    owner, repo = split_repo(repository)
    for token in (ticket, kind, operation):
        if not isinstance(token, str) or not _SEGMENT_RE.fullmatch(token) or token in {".", ".."}:
            raise ValueError(f"invalid lease URI component: {token!r}")
    if kind not in {"query", "command"}:
        raise ValueError(f"invalid lease URI kind: {kind!r}")
    return f"lease://{owner}/{repo}/ticket/{ticket}/{kind}/{operation}"


class TellMeshLeaseClient:
    """Thin fail-closed client bridging semcod/gitev to TellMesh `lease://`."""

    def __init__(
        self,
        *,
        endpoint: str | None = None,
        runtime: Any = None,
        db_path: str | Path | None = None,
        timeout: float = 5.0,
    ) -> None:
        if endpoint is None and runtime is None and db_path is None:
            env_ep = os.environ.get("TELLMESH_LEASE_ENDPOINT", "").strip()
            env_db = os.environ.get("TELLMESH_LEASE_DB", "").strip()
            if env_ep:
                endpoint = env_ep
            elif env_db:
                db_path = env_db
        self.endpoint = validate_loopback_endpoint(endpoint) if endpoint else None
        self.runtime = runtime
        self.db_path = Path(db_path).expanduser().resolve() if db_path else None
        self.timeout = timeout

    def _local_client(self):
        try:
            from urilease import LeaseClient
        except ModuleNotFoundError as exc:
            raise RuntimeError("tellmesh_lease_provider_unavailable") from exc
        return LeaseClient(db_path=self.db_path)

    def call(
        self,
        uri: str,
        payload: dict[str, Any] | None = None,
        *,
        approved: bool = False,
    ) -> dict[str, Any]:
        if not isinstance(uri, str) or not uri.startswith("lease://") or any(c.isspace() for c in uri):
            raise ValueError(f"invalid lease:// URI: {uri!r}")
        req_payload = dict(payload or {})
        req_context = {"approved": bool(approved)}
        if self.runtime is not None:
            raw = self.runtime.call(uri, req_payload, req_context)
            data = raw.to_dict() if hasattr(raw, "to_dict") else dict(raw)
        elif self.endpoint is not None:
            body = json.dumps({"uri": uri, "payload": req_payload, "context": req_context}).encode("utf-8")
            req = urllib.request.Request(
                self.endpoint,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
            try:
                with opener.open(req, timeout=self.timeout) as resp:
                    raw_bytes = resp.read(_MAX_RESPONSE_BYTES + 1)
            except urllib.error.HTTPError as err:
                raw_bytes = err.read(_MAX_RESPONSE_BYTES + 1)
            if len(raw_bytes) > _MAX_RESPONSE_BYTES:
                raise ValueError("oversized TellMesh lease:// response")
            data = json.loads(raw_bytes.decode("utf-8"))
        elif self.db_path is not None:
            data = self._local_client().call(uri, req_payload, req_context)
        else:
            raise RuntimeError("tellmesh_lease_provider_unavailable")
        if isinstance(data, dict):
            data = dict(data, publication_authorized=False)
        return data

    def health(self) -> dict[str, Any]:
        return self.call("lease://runtime/query/health")

    def list_leases(self, *, repository: str | None = None, active_only: bool = False) -> dict[str, Any]:
        return self.call(
            "lease://runtime/query/list",
            {"repository": repository, "active_only": active_only},
        )

    def get(self, repository: str, ticket: str) -> dict[str, Any]:
        return self.call(lease_uri(repository, ticket, "query", "get"))

    def history(self, repository: str, ticket: str) -> dict[str, Any]:
        return self.call(lease_uri(repository, ticket, "query", "history"))

    def check_writer(
        self,
        repository: str,
        ticket: str,
        *,
        operation: str,
        ref: str = "",
        actor: str = "",
        session: str = "",
        revision: int | None = None,
        fencing: int | None = None,
        sha: str = "",
        merged_into_target: bool = False,
    ) -> dict[str, Any]:
        return self.call(
            lease_uri(repository, ticket, "query", "check-writer"),
            {
                "operation": operation,
                "ref": ref,
                "actor": actor,
                "session": session,
                "revision": revision,
                "fencing": fencing,
                "sha": sha,
                "merged_into_target": merged_into_target,
            },
        )

    def claim(
        self,
        repository: str,
        ticket: str,
        *,
        slug: str,
        workstream: str,
        owner_actor: str,
        owner_session: str,
        target_branch: str = "main",
        approved: bool = True,
    ) -> dict[str, Any]:
        return self.call(
            lease_uri(repository, ticket, "command", "claim"),
            {
                "slug": slug,
                "workstream": workstream,
                "owner_actor": owner_actor,
                "owner_session": owner_session,
                "target_branch": target_branch,
            },
            approved=approved,
        )

    def transition(
        self,
        repository: str,
        ticket: str,
        *,
        action: str,
        expected_revision: int,
        expected_fencing_token: int,
        expected_phase: str,
        requested_by: str,
        idempotency_key: str,
        target_head_sha: str | None = None,
        approved: bool = True,
    ) -> dict[str, Any]:
        return self.call(
            lease_uri(repository, ticket, "command", "transition"),
            {
                "action": action,
                "expected_revision": expected_revision,
                "expected_fencing_token": expected_fencing_token,
                "expected_phase": expected_phase,
                "requested_by": requested_by,
                "idempotency_key": idempotency_key,
                "target_head_sha": target_head_sha,
            },
            approved=approved,
        )

    def settle(
        self,
        repository: str,
        ticket: str,
        *,
        receipt_ref: str,
        terminal_sha: str,
        outcome: str = "merged",
        pull_request: int | None = None,
        approved: bool = True,
    ) -> dict[str, Any]:
        return self.call(
            lease_uri(repository, ticket, "command", "settle"),
            {
                "receipt_ref": receipt_ref,
                "terminal_sha": terminal_sha,
                "outcome": outcome,
                "pull_request": pull_request,
            },
            approved=approved,
        )

    def sync_projection(
        self,
        repository: str,
        leases_dir: str | Path,
        *,
        direction: str = "export",
        approved: bool = True,
    ) -> dict[str, Any]:
        owner, repo = split_repo(repository)
        return self.call(
            f"lease://{owner}/{repo}/projection/command/sync",
            {"direction": direction, "leases_dir": str(leases_dir)},
            approved=approved,
        )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--endpoint")
    p.add_argument("--db")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("health")
    g = sub.add_parser("get")
    g.add_argument("--repo", required=True)
    g.add_argument("--ticket", required=True)
    args = p.parse_args(argv)
    try:
        client = TellMeshLeaseClient(endpoint=args.endpoint, db_path=args.db)
        if args.cmd == "health":
            out = client.health()
        else:
            out = client.get(args.repo, args.ticket)
    except (ValueError, RuntimeError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc), "publication_authorized": False}, indent=2))
        return 1
    print(json.dumps(out, indent=2))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
