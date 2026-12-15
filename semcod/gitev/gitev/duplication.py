"""Read-only duplicate candidates from pinned Git trees (trusted repositories)."""
import argparse
import collections
import hashlib
import json
import subprocess
from pathlib import Path
from . import symbols
from .mesh_analysis import plan, repository


def run_git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], stderr=subprocess.PIPE)


def _read_blobs(repo, oids):
    if not oids:
        return {}
    proc = subprocess.run(
        ['git', '-C', str(repo), 'cat-file', '--batch'],
        input=('\n'.join(oids) + '\n').encode('ascii'),
        check=True,
        capture_output=True,
    )
    out = proc.stdout
    pos = 0
    blobs = {}
    for oid in oids:
        nl = out.find(b'\n', pos)
        if nl == -1:
            raise ValueError(f'truncated git cat-file header for {oid}')
        header = out[pos:nl].split()
        pos = nl + 1
        if len(header) != 3 or header[1] != b'blob':
            raise ValueError(f'unexpected git cat-file entry for {oid}')
        size = int(header[2])
        end = pos + size
        if end > len(out):
            raise ValueError(f'truncated git cat-file body for {oid}')
        blobs[oid] = out[pos:end]
        pos = end + 1 if out[end:end + 1] == b'\n' else end
    return blobs


from .fingerprints import digest_bytes as digest


def analyze(root, org):
    groups = collections.defaultdict(list)
    cache = {}
    jobs = plan(root, org)
    files = 0
    errors = []
    for job in jobs:
        project, commit = job['project'], job['commit']
        repo = repository(root, project)
        entries = []
        for entry in run_git(repo, 'ls-tree', '-r', '-z', commit).split(b'\0'):
            if not entry:
                continue
            meta, path = entry.split(b'\t', 1)
            mode, kind, oid = meta.split()
            if kind != b'blob' or mode not in (b'100644', b'100755') or not path.endswith(b'.py'):
                continue
            name = path.decode('utf-8', 'surrogateescape')
            parts = Path(name).parts
            if any(part.startswith('.') for part in parts) or parts[-1] == 'wellmanifest_governance.py':
                continue
            entries.append((name, oid.decode('ascii')))
        blobs = _read_blobs(repo, sorted({oid for _, oid in entries}))
        for name, oid_str in entries:
            raw = blobs[oid_str]
            key = digest(raw)
            files += 1
            location = dict(project=project, commit=commit, path=name)
            groups['file', key].append(location)
            if key not in cache:
                try:
                    import ast
                    ast.parse(raw)
                    cache[key] = {n: digest(s.encode()) for n, s in symbols(raw).items()}
                except (SyntaxError, ValueError, UnicodeError) as exc:
                    cache[key] = None
            if cache[key] is None:
                errors.append(location)
                continue
            for name, fingerprint in cache[key].items():
                groups['symbol', fingerprint].append(dict(location, symbol=name))
    duplicates = [dict(kind=kind, sha256=key, occurrences=locations,
                       projects=sorted({x['project'] for x in locations}))
                  for (kind,key), locations in sorted(groups.items())
                  if len({x['project'] for x in locations}) > 1]
    return dict(schema='gitev.duplication.v1', repositories=len(jobs), files=files,
                unique_contents=len(cache), parse_errors=errors, duplicates=duplicates,
                behavioral_verified=False, execution_authorized=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--org', required=True)
    a = p.parse_args(argv)
    print(json.dumps(analyze(a.root, a.org), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
