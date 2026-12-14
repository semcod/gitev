"""Read-only structural audit; historical evidence is optional and separate."""
import argparse
import ast
import json
from pathlib import Path
import subprocess
from . import scan


def audit(root):
    root = Path(root).resolve()
    package = root / 'gitev'
    if not package.is_dir():
        raise ValueError('expected GitEv project root')
    rows = []
    errors = []
    for path in sorted(package.glob('*.py')):
        if path.is_symlink():
            continue
        try:
            source = path.read_text(encoding='utf-8')
            tree = ast.parse(source)
        except (OSError, UnicodeError, SyntaxError) as exc:
            errors.append({'file': path.name, 'error': str(exc)})
            continue
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.level == 1 and node.module:
                    imports.add(node.module.split('.')[0])
                elif node.module and node.module.startswith('gitev.'):
                    imports.add(node.module.split('.')[1])
            elif isinstance(node, ast.Import):
                imports.update(a.name.split('.')[1] for a in node.names if a.name.startswith('gitev.'))
        functions = [dict(name=n.name, line=n.lineno, lines=n.end_lineno-n.lineno+1) for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
        rows.append(dict(module=path.stem, lines=len(source.splitlines()), functions=functions, imports=sorted(imports)))
    names = {r['module'] for r in rows}
    for r in rows:
        r['consumers'] = sorted(x['module'] for x in rows if r['module'] in x['imports'])
        r['internal_dependencies'] = sorted(names.intersection(r['imports']))
    history = None
    try:
        top = subprocess.check_output(['git','-C',str(root),'rev-parse','--show-toplevel'],stderr=subprocess.DEVNULL,text=True).strip()
        if Path(top).resolve() == root:
            from collections import Counter
            counts = Counter(e for commit in scan(root) for e in commit['entities'])
            history = dict(counts)
    except (OSError, subprocess.CalledProcessError):
        pass
    return dict(modules=sorted(rows,key=lambda r:(-r['lines'],r['module'])), errors=errors, history=history, history_status='available' if history is not None else 'unavailable', execution_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(audit(a.root),indent=2))

if __name__ == '__main__':
    main()
