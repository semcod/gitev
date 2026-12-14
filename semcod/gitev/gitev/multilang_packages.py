"""Read-only metadata lookup by exact package name and optional version."""
import argparse
import json
import re
from urllib.parse import quote, urlsplit
from urllib.request import urlopen
from .external_packages import pypi, normalize


def lookup(ecosystem, name, version=None, *, online=False, fetch=None):
    if not online:
        raise ValueError('explicit online opt-in required')
    patterns = {'npm': r'(?:@[a-z0-9._-]+/)?[a-z0-9][a-z0-9._-]*', 'cargo': r'[A-Za-z0-9][A-Za-z0-9_-]*', 'composer': r'[a-z0-9][a-z0-9_.-]*/[a-z0-9][a-z0-9_.-]*'}
    if ecosystem == 'pypi':
        row = pypi(name, fetch)
        if version is not None and row['version'] != version:
            raise ValueError('version mismatch')
        name = normalize(name)
    else:
        if ecosystem not in patterns or len(name) > 214 or not re.fullmatch(patterns[ecosystem], name):
            raise ValueError('invalid package identity')
        if version is not None and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.+_-]{0,127}', version):
            raise ValueError('invalid version')
        encoded = quote(name, safe='')
        url = {'npm': 'https://registry.npmjs.org/'+encoded, 'cargo': 'https://crates.io/api/v1/crates/'+encoded, 'composer': 'https://repo.packagist.org/p2/'+quote(name,safe='/')+'.json'}[ecosystem]
        if fetch is None:
            with urlopen(url, timeout=10) as response:
                if urlsplit(response.geturl()).netloc != urlsplit(url).netloc or urlsplit(response.geturl()).scheme != 'https':
                    raise ValueError('unexpected endpoint')
                raw = response.read(4_000_001)
        else:
            raw = fetch(url)
        if len(raw)>4_000_000:
            raise ValueError('metadata too large')
        data=json.loads(raw)
        if ecosystem=='npm':
            selected=version or data['dist-tags']['latest']
            item=data['versions'][selected]
            if item['name']!=name or item['version']!=selected: raise ValueError('identity mismatch')
            row=dict(version=selected, summary=item.get('description'), license_declared=item.get('license'), requires=item.get('dependencies',{}), integrity=item.get('dist',{}).get('integrity'))
        elif ecosystem=='cargo':
            if data['crate']['id']!=name: raise ValueError('identity mismatch')
            selected=version or data['crate']['max_stable_version']
            item=next((x for x in data['versions'] if x['num']==selected),None)
            if item is None or item.get('crate')!=name: raise ValueError('identity mismatch')
            row=dict(version=selected, summary=data['crate'].get('description'), license_declared=item.get('license'), requires=None, integrity=item.get('checksum'), yanked=item.get('yanked'))
        else:
            if version is None: raise ValueError('composer requires explicit version')
            item=next((x for x in data['packages'][name] if x.get('version')==version),None)
            if item is None or item.get('name')!=name: raise ValueError('identity mismatch or compressed metadata')
            row=dict(version=version, summary=item.get('description'), license_declared=item.get('license'), requires=item.get('require'), integrity=None)
    return dict(row, ecosystem=ecosystem, name=name, purl='pkg:'+ecosystem+'/'+quote(name,safe='/')+'@'+quote(row['version'],safe=''), execution_authorized=False, publication_authorized=False, license_verified=False, vulnerability_verified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ecosystem', choices=['pypi','npm','cargo','composer'],required=True)
    p.add_argument('--name',required=True)
    p.add_argument('--version')
    p.add_argument('--online',action='store_true')
    a=p.parse_args()
    print(json.dumps(lookup(a.ecosystem,a.name,a.version,online=a.online),indent=2))

if __name__=='__main__': main()
