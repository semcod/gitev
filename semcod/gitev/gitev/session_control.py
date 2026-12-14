"""Cooperative cancellation; never signal a PID from a persisted record."""
import json
import os
import re
import socket
import time
from pathlib import Path


def identity(pid):
    try:
        stat = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
        if stat[0] == 'Z': return None
        return dict(pid=pid, start_ticks=stat[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), host=socket.gethostname())
    except (OSError, IndexError):
        return None


def inspect(record):
    result = dict(record)
    if record.get('status') == 'running':
        owner = record.get('owner')
        if not owner or owner.get('host') != socket.gethostname():
            result['observed_status'] = 'unknown'
        else:
            result['observed_status'] = 'running' if identity(owner['pid']) == owner else 'reconciliation_required'
    else:
        result['observed_status'] = record.get('status')
    return result


def request_stop(state, session_id):
    if not re.fullmatch(r'[0-9a-f]{32}', session_id): raise ValueError('invalid session id')
    ledger = Path(state)/'session-status'
    record = inspect(json.loads((ledger/(session_id+'.json')).read_text()))
    if record['observed_status'] != 'running': raise ValueError('session not confirmed running; reconciliation required')
    marker = ledger/(session_id+'.stop')
    try:
        with marker.open('x') as f: f.write(str(time.time()))
    except FileExistsError: pass
    return dict(status='stop_requested', session_id=session_id, publication_authorized=False)


def check_stop(marker):
    if Path(marker).exists(): raise RuntimeError('cooperative cancellation requested')
