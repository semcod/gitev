"""Index explicitly exported Code2Logic function representations; advisory only."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(',', ':')).encode()).hexdigest()


def compare(records):
    groups = {}
    seen = set()
    for r in records:
        project, commit, symbol, version, logic = (r[k] for k in ('project','commit','symbol','version','logic'))
        if not all(isinstance(x, str) and x for x in (project, commit, symbol, version)) or len(project.split('/')) != 2 or not logic:
            raise ValueError('invalid function reference or empty logic')
        identity = (project, commit, symbol)
        if identity in seen:
            raise ValueError('duplicate function reference')
        seen.add(identity)
        fp = digest({'version': version, 'logic': logic})
        groups.setdefault(fp, []).append(dict(project=project, commit=commit, symbol=symbol, version=version))
    return dict(schema='gitev.logic_similarity.v1', candidates=[dict(sha256=k, occurrences=sorted(v,key=lambda x:(x['project'],x['commit'],x['symbol']))) for k,v in sorted(groups.items()) if len({x['project'] for x in v})>1], behavioral_verified=False, freshness_verified=False, execution_authorized=False, publication_authorized=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--records', type=Path, required=True)
    a = p.parse_args(argv)
    print(json.dumps(compare(json.loads(a.records.read_text())), indent=2))

if __name__ == '__main__':
    main()
