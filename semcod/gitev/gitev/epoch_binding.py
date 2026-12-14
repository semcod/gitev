"""Advisory binding of two independently validated registry snapshots."""
import argparse
import json
from pathlib import Path
from uriops.discovery import digest
from uriops.epoch import validate_epoch


def content(snapshot):
    rows = snapshot['inventory']
    return {r['project']: [r['tree_digest'], r['files']] for r in rows}


def bind(source, sandbox, source_root, sandbox_root, projects):
    validate_epoch(source, source['revision'], source_root)
    validate_epoch(sandbox, sandbox['revision'], sandbox_root)
    if not projects or len(set(projects)) != len(projects):
        raise ValueError('unique explicit scope required')
    a, b = content(source), content(sandbox)
    if set(b) != set(projects) or not set(projects) <= set(a):
        raise ValueError('scope mismatch')
    selected = {p: a[p] for p in projects}
    if selected != b:
        raise ValueError('content mismatch')
    if source['compiler'] != sandbox['compiler']:
        raise ValueError('compiler mismatch')
    result = {'schema': 'gitev.epoch-binding.v1', 'source_epoch': source['revision'],
              'sandbox_epoch': sandbox['revision'], 'content_epoch': digest(selected),
              'projects': sorted(projects), 'execution_authorized': False,
              'publication_authorized': False}
    return dict(result, binding_sha256=digest(result))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'sandbox', 'source-root', 'sandbox-root'):
        p.add_argument('--'+key, required=True)
    p.add_argument('--project', action='append', required=True)
    a = p.parse_args()
    print(json.dumps(bind(json.loads(Path(a.source).read_text()), json.loads(Path(a.sandbox).read_text()), a.source_root, a.sandbox_root, a.project), indent=2))

if __name__ == '__main__': main()
