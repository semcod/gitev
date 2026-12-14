"""Read-only package discovery; metadata is not execution authority."""
import argparse
import importlib.metadata as md
import json
import re
from urllib.request import urlopen


def normalize(name):
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9._-]{0,198}[A-Za-z0-9])?', name):
        raise ValueError('invalid package name')
    return re.sub(r'[-_.]+', '-', name).lower()


def installed(query, distributions=None):
    q = query.strip().casefold()
    if not q:
        raise ValueError('empty query')
    rows = []
    for dist in md.distributions() if distributions is None else distributions:
        m = dist.metadata
        name = m.get('Name')
        if not name or q not in (name + ' ' + (m.get('Summary') or '')).casefold():
            continue
        rows.append(dict(source='installed', name=normalize(name), version=dist.version,
                         summary=m.get('Summary'), license_expression=m.get('License-Expression'),
                         license_declared=m.get('License'), requires=m.get_all('Requires-Dist') or []))
    return sorted(rows, key=lambda r: (r['name'], r['version']))


def pypi(name, fetch=None):
    name = normalize(name)
    url = 'https://pypi.org/pypi/' + name + '/json'
    if fetch is None:
        with urlopen(url, timeout=10) as response:
            if not response.geturl().startswith('https://pypi.org/'):
                raise ValueError('unexpected endpoint')
            raw = response.read(4_000_001)
    else:
        raw = fetch(url)
    if len(raw) > 4_000_000:
        raise ValueError('metadata too large')
    data = json.loads(raw)
    info = data['info']
    if normalize(info['name']) != name:
        raise ValueError('package identity mismatch')
    return dict(source='pypi', name=name, version=info['version'], summary=info.get('summary'),
                license_expression=info.get('license_expression'), license_declared=info.get('license'),
                requires=info.get('requires_dist') or [], requires_python=info.get('requires_python'),
                artifacts=[dict(filename=x['filename'], sha256=x['digests']['sha256'], yanked=x.get('yanked')) for x in data.get('urls', [])])


def discover(query, names=(), online=False, distributions=None, fetch=None):
    rows = installed(query, distributions)
    if names and not online:
        raise ValueError('explicit online opt-in required')
    rows.extend(pypi(name, fetch) for name in sorted(set(map(normalize, names))))
    return dict(schema='gitev.external-packages.v1', candidates=rows, license_verified=False,
                vulnerability_verified=False, execution_authorized=False, publication_authorized=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--query', required=True)
    p.add_argument('--pypi', action='append', default=[])
    p.add_argument('--online', action='store_true')
    a = p.parse_args()
    print(json.dumps(discover(a.query, a.pypi, a.online), indent=2))


if __name__ == '__main__':
    main()
