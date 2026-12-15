"""Local model smoke qualification using synthetic code; no generated code execution."""
import argparse
import ast
import json
import tempfile
import time
import urllib.request
from pathlib import Path
from gitev.decision import _NoRedirect
from gitev.live import Events
from gitev.ollama_runtime import select
from gitev.stream import PATCH_SCHEMA, generate
from gitev.typed_patch import validate, digest
from uriops.refresh import refresh


def discover(port):
    if not 1 <= port <= 65535:
        raise ValueError('invalid port')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    with opener.open(f'http://127.0.0.1:{port}/api/tags', timeout=5) as response:
        raw = response.read(1048577)
    if len(raw) > 1048576:
        raise ValueError('oversized response')
    return {m['name']: m.get('digest') for m in json.loads(raw)['models']}


def qualify(port=11434, discovery=discover, selector=select, generator=generate):
    report = dict(schema='gitev.ollama-qualification.v1', status='blocked', checks={}, production_ready=False, publication_authorized=False, generated_code_executed=False)
    checks = report['checks']
    try:
        models = discovery(port)
        checks['discovery'] = True
        required = ('d1:3b', 'qwen3:4b', 'qwen3:8b')
        report['models'] = {m: models.get(m) for m in required}
        checks['models_present'] = all(models.get(m) for m in required)
        if not checks['models_present']:
            return report
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp); root = base/'repos'; project = root/'demo'/'math'; project.mkdir(parents=True)
            original = b'def increment(x):\n    return x - 1\n'
            (project/'core.py').write_bytes(original)
            refresh(root, base/'registry')
            registry = base/'registry/current.json'
            events = Events(base/'events.jsonl', 'qualification')
            before = {'image':'synthetic','probes':{'syntax':{'status':'pass'},'unit':{'status':'pass'}}}
            after = {'image':'synthetic','probes':{'syntax':{'status':'pass'},'unit':{'status':'fail'}}}
            start = time.monotonic()
            decision = selector({'before':before,'after':after},registry,root,events,list(required[1:]),port=port,budget=1)
            report['decision_seconds'] = time.monotonic()-start
            checks['decision'] = decision.get('status')=='advisory' and decision.get('strategy') in required[1:]
            if not checks['decision']:
                return report
            for model in required[1:]:
                start = time.monotonic()
                kw = {'response_format': PATCH_SCHEMA} if generator is generate else {}
                response = generator('Return only JSON with before_sha256, old, new. Fix increment to return x + 1. '+json.dumps({'before_sha256':digest(original),'code':original.decode()}),events,model=model,port=port,**kw)
                updated = validate(response['content'],original)
                checks[model] = ast.dump(ast.parse(updated)) == ast.dump(ast.parse('def increment(x):\n    return x + 1\n'))
                report.setdefault('metrics',{})[model] = {'wall_seconds':time.monotonic()-start, **response.get('metrics',{})}
        checks['model_identity_stable'] = discovery(port)==models
        if all(checks.values()):
            report['status']='review_only'
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, SyntaxError) as exc:
        report['error_type']=type(exc).__name__
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--port',type=int,default=11434); p.add_argument('--out',required=True); a=p.parse_args()
    result=qualify(a.port)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x') as f: json.dump(result,f,indent=2)
    return 0 if result['status']=='review_only' else 1

if __name__=='__main__': raise SystemExit(main())
