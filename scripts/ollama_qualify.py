"""Local model smoke qualification using synthetic code; no generated code execution."""
import argparse
import ast
import json
import tempfile
import time
import urllib.request
from pathlib import Path
from gitev import oqllm
from gitev.decision import _NoRedirect
from gitev.live import Events
from gitev.model_authorization import DEFAULT_PROFILE
from gitev.ollama_runtime import select
from gitev.stream import PATCH_SCHEMA, generate
from gitev.typed_patch import validate, digest
from uriops.refresh import refresh


def discover(port=11434, opener=None, endpoint=None):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError('invalid port')
    origin = oqllm.resolve_origin(endpoint, port=port)
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    if oqllm.is_cloud(origin):
        req = urllib.request.Request(origin + '/v1/models/', headers=oqllm.headers(origin))
        with opener.open(req, timeout=10) as response:
            raw = response.read(1048577)
        if len(raw) > 1048576:
            raise ValueError('oversized response')
        catalog = {}
        for entry in json.loads(raw).get('data', []):
            name = entry.get('id')
            if not isinstance(name, str) or not name or name in catalog:
                raise ValueError('invalid or ambiguous model name')
            identity = entry.get('digest') or f"cloud:{entry.get('owned_by', '')}:{entry.get('created', '')}"
            if not isinstance(identity, str) or not identity.strip():
                raise ValueError('invalid model digest')
            catalog[name] = identity
        return catalog
    with opener.open(origin + '/api/tags', timeout=5) as response:
        raw = response.read(1048577)
    if len(raw) > 1048576:
        raise ValueError('oversized response')
    catalog = {}
    for entry in json.loads(raw)['models']:
        name = entry['name']
        if not isinstance(name, str) or not name or name in catalog:
            raise ValueError('invalid or ambiguous model name')
        identity = entry.get('digest')
        if identity is not None and (not isinstance(identity, str) or not identity.strip()):
            raise ValueError('invalid model digest')
        catalog[name] = identity
    return catalog


def qualify(port=11434, discovery=discover, selector=select, generator=generate):
    report = dict(schema='gitev.ollama-qualification.v1', status='blocked', checks={}, production_ready=False, publication_authorized=False, generated_code_executed=False)
    checks = report['checks']
    try:
        models = discovery(port)
        checks['discovery'] = True
        decider = DEFAULT_PROFILE['decision']
        generators = tuple(DEFAULT_PROFILE['generators'])
        required = (decider, *generators)
        report['models'] = {m: models.get(m) for m in required}
        # System One can advertise a named llama.cpp model without an Ollama digest.
        # The live decision must still echo the exact model and a permitted choice.
        available = {m: isinstance(models.get(m), str) and bool(models[m].strip())
                     for m in required}
        report['digests_available'] = available
        checks['models_present'] = all(m in models for m in required)
        checks['generator_digests'] = all(available[m] for m in generators)
        if not all(checks.values()):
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
            decision = selector({'before': before, 'after': after}, registry, root, events,
                                list(generators), model=decider, port=port, budget=1)
            report['decision_seconds'] = time.monotonic()-start
            checks['decision'] = decision.get('status')=='advisory' and decision.get('strategy') in generators
            if not checks['decision']:
                return report
            for model in generators:
                start = time.monotonic()
                kw = {'response_format': PATCH_SCHEMA} if generator is generate else {}
                response = generator('Return only JSON with before_sha256, old, new. Fix increment to return x + 1. '+json.dumps({'before_sha256':digest(original),'code':original.decode()}),events,model=model,port=port,**kw)
                updated = validate(response['content'],original)
                checks[model] = ast.dump(ast.parse(updated)) == ast.dump(ast.parse('def increment(x):\n    return x + 1\n'))
                report.setdefault('metrics',{})[model] = {'wall_seconds':time.monotonic()-start, **response.get('metrics',{})}
        current = discovery(port)
        checks['model_identity_stable'] = all(
            m in current and current[m] == report['models'][m] for m in required
        )
        if all(checks.values()):
            report['status']='review_only'
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, SyntaxError, AttributeError) as exc:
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
