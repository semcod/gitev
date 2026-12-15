import importlib.util
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from gitev.lease_mesh import TellMeshLeaseClient, lease_uri, split_repo

_HAS_URILEASE = importlib.util.find_spec("urilease") is not None
_HAS_TELLMESH_RUNTIME = (
    _HAS_URILEASE
    and importlib.util.find_spec("uri_control") is not None
    and importlib.util.find_spec("yaml") is not None
)


def _env():
    gitev_root = Path(__file__).resolve().parents[1]
    uriops_root = Path(__file__).resolve().parents[2] / "uriops"
    return {**os.environ, "PYTHONPATH": f"{gitev_root}{os.pathsep}{uriops_root}"}


def test_uri_building_and_ssrf_validation():
    assert split_repo("semcod/gitev") == ("semcod", "gitev")
    assert lease_uri("semcod/gitev", "ticket-026", "query", "get") == "lease://semcod/gitev/ticket/ticket-026/query/get"
    for bad in ("../etc", "semcod", "semcod/gitev/extra"):
        with pytest.raises(ValueError):
            split_repo(bad)
    for bad_ep in ("https://example.com:8799/uri/call", "http://10.0.0.1:8799/uri/call", "http://127.0.0.1:8799/other"):
        with pytest.raises(ValueError):
            TellMeshLeaseClient(endpoint=bad_ep)


def test_unconfigured_client_fails_closed():
    client = TellMeshLeaseClient()
    with pytest.raises(RuntimeError, match="tellmesh_lease_provider_unavailable"):
        client.health()


def test_loopback_http_bridge_and_cli(tmp_path):
    recorded = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length") or "0")).decode("utf-8")
            req = json.loads(raw)
            recorded.append(req)
            resp = json.dumps({"ok": True, "uri": req["uri"], "result": {"scheme": "lease"}}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        ep = f"http://127.0.0.1:{port}/uri/call"
        client = TellMeshLeaseClient(endpoint=ep)
        res = client.claim(
            "semcod/gitev",
            "ticket-500",
            slug="bridge",
            workstream="application",
            owner_actor="agent:antigravity",
            owner_session="sess-500",
        )
        assert res["ok"] is True
        assert res["publication_authorized"] is False
        assert recorded[0]["uri"] == "lease://semcod/gitev/ticket/ticket-500/command/claim"
        assert recorded[0]["context"]["approved"] is True

        cli = subprocess.run(
            [sys.executable, "-m", "gitev.lease_mesh", "--endpoint", ep, "health"],
            capture_output=True, text=True, env=_env(),
        )
        assert cli.returncode == 0
        payload = json.loads(cli.stdout)
        assert payload["ok"] is True
        assert payload["publication_authorized"] is False
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.skipif(not _HAS_URILEASE, reason="tellmesh/urilease not installed")
def test_live_tellmesh_urilease_http_and_db(tmp_path):
    from urilease.cli import _make_handler
    from urilease.client import LocalEdgeRuntime

    # 1. Direct SQLite urilease delegation
    direct_db = tmp_path / "direct.sqlite"
    direct_client = TellMeshLeaseClient(db_path=direct_db)
    c1 = direct_client.claim(
        "semcod/gitev",
        "ticket-601",
        slug="tellmesh-db",
        workstream="application",
        owner_actor="agent:antigravity",
        owner_session="sess-601",
    )
    assert c1["ok"] is True
    assert c1["result"]["lease"]["phase"] == "claimed"
    assert c1["publication_authorized"] is False

    # 2. Loopback TellMesh HTTP server backed by urilease
    http_db = tmp_path / "http.sqlite"
    edge = LocalEdgeRuntime(http_db)
    server = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(edge))
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        http_client = TellMeshLeaseClient(endpoint=f"http://127.0.0.1:{port}/uri/call")
        c2 = http_client.claim(
            "semcod/gitev",
            "ticket-602",
            slug="tellmesh-http",
            workstream="application",
            owner_actor="agent:antigravity",
            owner_session="sess-602",
        )
        assert c2["ok"] is True
        settled = http_client.settle(
            "semcod/gitev",
            "ticket-602",
            receipt_ref="receipt:manual-owner-override:semcod/gitev:602",
            terminal_sha="c" * 40,
            pull_request=602,
        )
        assert settled["ok"] is True
        assert settled["result"]["lease"]["phase"] == "released"
        check_del = http_client.check_writer(
            "semcod/gitev",
            "ticket-602",
            operation="delete",
            ref="refs/heads/ticket/602-tellmesh-http",
            sha="c" * 40,
            merged_into_target=True,
        )
        assert check_del["result"]["ok"] is True
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.skipif(not _HAS_TELLMESH_RUNTIME, reason="tellmesh/urilease, uri_control, or PyYAML not installed")
def test_live_tellmesh_uricontrol_runtime(tmp_path):
    from uri_control.edge.runtime import Runtime
    import urilease

    rt_db = tmp_path / "rt.sqlite"
    rt = Runtime(events_path=tmp_path / "events.jsonl", config={"lease": {"path": str(rt_db)}})
    urilease.register(rt)
    rt_client = TellMeshLeaseClient(runtime=rt)
    claimed = rt_client.claim(
        "semcod/gitev",
        "ticket-603",
        slug="tellmesh-rt",
        workstream="application",
        owner_actor="agent:antigravity",
        owner_session="sess-603",
    )
    assert claimed["ok"] is True
    assert claimed["result"]["lease"]["phase"] == "claimed"
    assert claimed["publication_authorized"] is False
