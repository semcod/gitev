import json
import os
import subprocess
import sys
from pathlib import Path
from gitev.runtime_launcher import main

def test_init_status(tmp_path,capsys):
    root=tmp_path/'root'; root.mkdir(); a=root/'a'; b=root/'b'; a.mkdir(); b.mkdir(); state=tmp_path/'state'
    args=['init','--root',str(root),'--source',str(a),'--target',str(b),'--state',str(state)]
    assert main(args)==0
    assert main(args)==2
    assert main(['status','--config',str(state/'runtime.json')])==0
    assert json.loads((state/'runtime.json').read_text())['publication_authorized'] is False

def test_overlap(tmp_path):
    a=tmp_path/'a'; b=tmp_path/'b'; a.mkdir(); b.mkdir()
    assert main(['init','--root',str(tmp_path),'--source',str(a),'--target',str(b),'--state',str(tmp_path/'state')])==2

def test_module_entrypoint(tmp_path):
    """Verify `python -m gitev.runtime_launcher` dispatches to main()."""
    gitev_root = Path(__file__).resolve().parents[1]
    uriops_root = Path(__file__).resolve().parents[2] / 'uriops'
    env = {**os.environ, 'PYTHONPATH': f'{gitev_root}{os.pathsep}{uriops_root}'}

    root = tmp_path / 'root'
    root.mkdir()
    source = root / 'source'
    target = root / 'target'
    source.mkdir()
    target.mkdir()
    state = tmp_path / 'state'

    init_proc = subprocess.run(
        [
            sys.executable, '-m', 'gitev.runtime_launcher',
            'init', '--root', str(root), '--source', str(source),
            '--target', str(target), '--state', str(state),
        ],
        capture_output=True, text=True, env=env,
    )
    assert init_proc.returncode == 0
    init_payload = json.loads(init_proc.stdout)
    assert init_payload['schema'] == 'gitev.runtime.v1'
    assert init_payload['publication_authorized'] is False

    status_proc = subprocess.run(
        [
            sys.executable, '-m', 'gitev.runtime_launcher',
            'status', '--config', str(state / 'runtime.json'),
        ],
        capture_output=True, text=True, env=env,
    )
    assert status_proc.returncode == 0
    status_payload = json.loads(status_proc.stdout)
    assert status_payload['status'] == 'preview'
    assert status_payload['publication_authorized'] is False

    empty_proc = subprocess.run(
        [sys.executable, '-m', 'gitev.runtime_launcher'],
        capture_output=True, text=True, env=env,
    )
    assert empty_proc.returncode != 0


def test_doctor_and_lease_tellmesh_bridge(tmp_path, capsys, monkeypatch):
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    monkeypatch.delenv('TELLMESH_LEASE_ENDPOINT', raising=False)
    monkeypatch.delenv('TELLMESH_LEASE_DB', raising=False)

    root = tmp_path / 'root'
    root.mkdir()
    a = root / 'a'
    b = root / 'b'
    a.mkdir()
    b.mkdir()
    state = tmp_path / 'state'

    assert main(['init', '--root', str(root), '--source', str(a), '--target', str(b), '--state', str(state)]) == 0
    capsys.readouterr()

    assert main(['doctor', '--config', str(state / 'runtime.json')]) == 0
    doc_unconfigured = json.loads(capsys.readouterr().out)
    assert doc_unconfigured['tellmesh_lease'] == {'configured': False, 'ready': False}
    assert doc_unconfigured['production_ready'] is False

    assert main(['lease', 'health']) == 2
    blocked = json.loads(capsys.readouterr().out)
    assert blocked['status'] == 'blocked'
    assert 'tellmesh_lease_provider_unavailable' in blocked['error']

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get('Content-Length') or '0')).decode('utf-8')
            req = json.loads(raw)
            uri = req['uri']
            if uri.endswith('/query/health'):
                body = {'ok': True, 'uri': uri, 'result': {'scheme': 'lease', 'status': 'ok'}}
            else:
                body = {
                    'ok': True,
                    'uri': uri,
                    'result': {'lease': {'repository': 'semcod/gitev', 'ticket': 'ticket-028', 'phase': 'claimed'}},
                }
            payload = json.dumps(body).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        ep = f'http://127.0.0.1:{port}/uri/call'

        assert main(['doctor', '--config', str(state / 'runtime.json'), '--lease-endpoint', ep]) == 0
        doc_live = json.loads(capsys.readouterr().out)
        assert doc_live['tellmesh_lease']['configured'] is True
        assert doc_live['tellmesh_lease']['ready'] is True
        assert doc_live['production_ready'] is False

        assert main(['lease', '--endpoint', ep, 'health']) == 0
        health_out = json.loads(capsys.readouterr().out)
        assert health_out['ok'] is True
        assert health_out['publication_authorized'] is False

        assert main([
            'lease', '--endpoint', ep, 'get',
            '--repo', 'semcod/gitev', '--ticket', 'ticket-028',
        ]) == 0
        get_out = json.loads(capsys.readouterr().out)
        assert get_out['ok'] is True
        assert get_out['result']['lease']['ticket'] == 'ticket-028'
        assert get_out['publication_authorized'] is False

        assert main(['lease', '--endpoint', ep, 'get']) == 2
        missing_args = json.loads(capsys.readouterr().out)
        assert missing_args['status'] == 'blocked'
    finally:
        server.shutdown()
        server.server_close()
