"""Bounded local container execution with explicit cleanup and readiness probe."""
import argparse
import json
import shutil
import subprocess
import uuid


def probe(engine='docker'):
    if engine not in ('docker', 'podman'):
        raise ValueError('unsupported engine')
    if not shutil.which(engine):
        return {'engine': engine, 'ready': False, 'reason': 'cli_missing'}
    try:
        p = subprocess.run([engine, 'info'], capture_output=True, timeout=10)
        return {'engine': engine, 'ready': p.returncode == 0, 'reason': 'ok' if p.returncode == 0 else 'info_failed'}
    except (OSError, subprocess.TimeoutExpired):
        return {'engine': engine, 'ready': False, 'reason': 'probe_failed'}


def execute(cmd, *, engine='docker', runner=None, **kwargs):
    if engine not in ('docker', 'podman') or cmd[:2] != ['docker', 'run']:
        raise ValueError('unsupported container command')
    if '--name' in cmd or any(x.startswith('--name=') for x in cmd):
        raise ValueError('unexpected container name')
    runner = runner or subprocess.run
    name = 'gitev-' + uuid.uuid4().hex
    command = [engine, 'run', '--name', name, *cmd[2:]]
    try:
        return runner(command, **kwargs)
    except subprocess.TimeoutExpired:
        try:
            runner([engine, 'rm', '-f', name], capture_output=True, timeout=15, check=True)
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError('container cleanup unconfirmed: ' + name) from exc
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine', choices=['docker','podman'], default='docker')
    a = p.parse_args(); r = probe(a.engine); print(json.dumps(r)); return 0 if r['ready'] else 1
