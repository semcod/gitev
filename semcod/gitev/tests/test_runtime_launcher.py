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
