"""Bounded import repair in multi-repository sandbox; no model or publication authority."""
import ast
import json
from pathlib import Path
from .repair_loop import rewrite
from .reuse_registry import lookup
from .live import Events
from .four_state import inventory
from uriops.refresh import refresh


def repair(out, source, old, new, probe):
    out = Path(out).resolve(strict=True)
    base = out / 'candidate'
    manifest = json.loads((out / 'multi-manifest.json').read_text())
    p = Path(source)
    key = '/'.join(p.parts[:2])
    path = base / p
    if p.is_absolute() or '..' in p.parts or key not in manifest or path.resolve() != path or path.suffix != '.py' or path.stat().st_nlink != 1:
        raise ValueError('invalid candidate file')
    events = Events(out / 'events.jsonl', 'refactor-001')
    def snapshot():
        refresh(base, out / 'registry')
        return json.loads((out / 'registry/current.json').read_text())
    def observe():
        before = inventory(base)
        report = probe()
        if inventory(base) != before:
            raise RuntimeError('sensor workspace drift')
        return report
    report = observe()
    snap = snapshot()
    result = dict(status='blocked_evidence', registry_revision=snap['revision'], execution_authorized=False, publication_authorized=False, llm_calls=0)
    changes = report.get('diff', {}).get('changes', [])
    if not changes or any(c.get('before') != 'pass' or c.get('after') not in ('pass','fail') for c in changes):
        return result
    if not any(c.get('classification') == 'regression' and c.get('after') == 'fail' for c in changes):
        return dict(result, status='no_regression')
    original = path.read_bytes()
    text = original.decode('utf-8')
    updated, count = rewrite(text, old, new)
    if not count:
        return dict(result, status='no_match')
    scopes = ['scope://github.com/'+k for k in manifest]
    names = sorted({a.name for n in ast.walk(ast.parse(text)) if isinstance(n, ast.ImportFrom) and n.level == 0 and n.module == old for a in n.names})
    # Lookup is advisory; it does not prove that the target module exports a symbol.
    menus = [lookup(snap, base, snap['revision'], scopes, name) for name in names if name != '*']
    result['reuse_menus'] = menus
    if path.read_bytes() != original:
        raise RuntimeError('candidate drift')
    events.emit('policy', 'Deterministic repair before model escalation', kind='REPAIR_STARTED')
    try:
        path.write_bytes(updated.encode('utf-8'))
        snapshot()
        after = observe()
        result['attempt_evidence'] = after
        if after.get('suite_passed') is True:
            result.update(status='sandbox_repaired', registry_revision=snapshot()['revision'])
            events.emit('logs', 'Configured integration suite passed', kind='VALIDATION_PASSED')
            return result
    except BaseException:
        path.write_bytes(original)
        snapshot()
        raise
    path.write_bytes(original)
    result.update(status='repair_reverted', registry_revision=snapshot()['revision'])
    events.emit('logs', 'Import repair reverted', kind='ROLLBACK_COMPLETED')
    return result
