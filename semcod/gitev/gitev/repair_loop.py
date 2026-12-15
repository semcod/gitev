"""Bounded deterministic import repair on a prepared four-state session."""
import argparse
import ast
import json
from pathlib import Path
from .four_state import inventory, compare
from .live import Events


def rewrite(text, old, new, *, symbol=None):
    old_level = len(old) - len(old.lstrip('.'))
    old_mod = old[old_level:]
    if (
        not new
        or not all(x.isidentifier() for x in new.split('.'))
        or (old_level == 0 and not old_mod)
        or (old_mod and not all(x.isidentifier() for x in old_mod.split('.')))
        or old == new
        or (symbol is not None and (not isinstance(symbol, str) or not symbol.isidentifier()))
    ):
        raise ValueError('distinct absolute module names required')
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == old_level and node.module == (old_mod or None):
            if symbol is not None:
                names = [alias.name for alias in node.names]
                if symbol not in names:
                    continue
                if node.lineno != node.end_lineno:
                    raise ValueError('multiline import unsupported')
                if len(node.names) > 1:
                    raw_line = lines[node.lineno - 1]
                    indent = raw_line[:len(raw_line) - len(raw_line.lstrip())]
                    eol = '\r\n' if raw_line.endswith('\r\n') else ('\n' if raw_line.endswith('\n') else '')
                    fmt = lambda a: f'{a.name} as {a.asname}' if a.asname else a.name
                    kept = [fmt(a) for a in node.names if a.name != symbol]
                    moved = [fmt(a) for a in node.names if a.name == symbol]
                    lines[node.lineno - 1] = f'{indent}from {old} import {", ".join(kept)}{eol}{indent}from {new} import {", ".join(moved)}{eol}'
                    count += 1
                    continue
            if node.lineno != node.end_lineno:
                raise ValueError('multiline import unsupported')
            import re
            i = node.lineno-1
            pattern = r'^(\s*from\s+)'+re.escape(old)+r'(\s+import\s+)'
            lines[i], n = re.subn(pattern, lambda m:m[1]+new+m[2], lines[i], count=1)
            if n != 1: raise ValueError('unsupported import layout')
            count += n
    result = ''.join(lines)
    ast.parse(result)
    return result, count


def run(out, side, file, old, new, image, runner=None):
    out = Path(out).resolve(strict=True)
    if side not in ('source','target'): raise ValueError('invalid side')
    root = out/'candidate'/side
    p = root/file
    if Path(file).is_absolute() or '..' in Path(file).parts or p.suffix != '.py' or not p.resolve().is_relative_to(root.resolve()):
        raise ValueError('invalid file')
    for folder in (out/'candidate',root,out/'baseline',out/'baseline'/side):
        if folder.is_symlink(): raise ValueError('symlink')
    inventory(root)
    if p.stat().st_nlink != 1: raise ValueError('hardlink')
    events = Events(out/'events.jsonl','refactor-001')
    kw = {} if runner is None else {'runner':runner}
    def probe(): return compare(out,image,**kw)
    before = probe()
    def healthy(report):
        return all(c['before']=='pass' and c['after']=='pass' for s in ('source','target') for c in report[s]['diff']['changes'])
    changes = [c for s in ('source','target') for c in before[s]['diff']['changes']]
    if any(c['before']!='pass' or c['after']=='unavailable' for c in changes) or not any(c['classification']=='regression' for c in changes):
        return {'status':'blocked_no_eligible_regression','publication_authorized':False}
    original = p.read_bytes(); text = original.decode('utf-8'); updated,count = rewrite(text,old,new)
    if not count: return {'status':'no_matching_import','publication_authorized':False}
    if p.read_bytes()!=original: raise RuntimeError('candidate drift')
    events.emit('policy','Deterministic import repair started; candidate only',kind='REPAIR_STARTED')
    p.write_bytes(updated.encode())
    try:
        events.emit('architecture',f'Import rewritten: {side}/{file}',kind='IMPORT_REWRITTEN')
        after = probe()
        if healthy(after):
            events.emit('logs','Configured probes passed; publication blocked',kind='VALIDATION_PASSED')
            return {'status':'probes_passed','rewrites':count,'publication_authorized':False}
    except Exception:
        p.write_bytes(original)
        raise
    p.write_bytes(original)
    events.emit('logs','Candidate import repair reverted',kind='ROLLBACK_COMPLETED')
    return {'status':'repair_reverted','publication_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('out','side','file','old','new','image'): p.add_argument('--'+k,required=True)
    print(json.dumps(run(**vars(p.parse_args())),indent=2))

if __name__=='__main__': main()
