"""Run bounded repair variants on trusted Git worktrees; never publish."""
import argparse
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .worktrees import prepare, inspect
from .strategy_benchmark import chat
from .decision import MODEL
from .typed_patch import validate, digest
from .repair_loop import rewrite

STRATEGIES = ('deterministic', 'qwen4b', 'qwen8b', 'd1_qwen4b', 'd1_qwen8b')


def run(projects, out, project, file, old, new, expected, workers=4, model_workers=1, backend=None):
    if not 1 <= workers <= 16 or not 1 <= model_workers <= workers:
        raise ValueError('invalid worker limits')
    rel = Path(file)
    if rel.is_absolute() or '..' in rel.parts or rel.suffix != '.py' or project not in projects:
        raise ValueError('invalid task scope')
    original = Path(projects[project]).resolve() / rel
    if not original.is_file() or original.is_symlink():
        raise ValueError('source file required')
    out = Path(out).resolve()
    prepare(projects, out, ('baseline', *STRATEGIES))
    source = (out / 'baseline' / project / rel).read_bytes()
    gate = threading.BoundedSemaphore(model_workers)
    def execute(strategy):
        start = time.monotonic(); calls = 0; tokens = []; status = 'unavailable'; error = None
        def ask(model, prompt, schema):
            nonlocal calls
            with gate:
                calls += 1
                result = backend(model, json.dumps(prompt), schema)
            a,b = result.get('prompt_eval_count'), result.get('eval_count')
            tokens.append(a+b if type(a) is int and type(b) is int and min(a,b)>=0 else None)
            return result['message']['content']
        try:
            choice = 'deterministic' if strategy == 'deterministic' else 'generate'
            if strategy.startswith('d1_') and backend:
                response = json.loads(ask(MODEL, {'code':source.decode(), 'old_module':old,'new_module':new}, {'type':'object','required':['strategy'],'additionalProperties':False,'properties':{'strategy':{'enum':['deterministic','generate','STOP']}}}))
                if set(response) != {'strategy'} or response['strategy'] not in ('deterministic','generate','STOP'): raise ValueError('invalid decision')
                choice = response['strategy']
            output = None
            if choice == 'deterministic': output = rewrite(source.decode(),old,new)[0].encode()
            elif choice == 'STOP': status = 'abstained'
            elif backend:
                model = 'qwen3:4b' if strategy.endswith('4b') else 'qwen3:8b'
                raw = ask(model, {'code':source.decode(),'old_module':old,'new_module':new,'before_sha256':digest(source)}, {'type':'object','required':['before_sha256','old','new'],'additionalProperties':False,'properties':{k:{'type':'string'} for k in ('before_sha256','old','new')}})
                output = validate(raw,source)
            if output is not None:
                dest = out / strategy / project / rel
                if dest.read_bytes() != source: raise ValueError('candidate changed')
                compile(output, str(rel), 'exec')
                dest.write_bytes(output)
                status = 'pass' if output == expected else 'fail'
        except Exception as exc:
            status = 'error'; error = type(exc).__name__
        return dict(strategy=strategy,status=status,calls=calls,tokens=sum(tokens) if len(tokens)==calls and None not in tokens and status!='unavailable' else None,seconds=time.monotonic()-start,error=error)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(execute, STRATEGIES))
    states = inspect(out)
    if any(v['changes'] or v['head'] != v['baseline_commit'] for v in states['baseline'].values()): raise ValueError('baseline changed')
    report = dict(rows=rows, validation='exact_bytes_and_syntax_only', backend='injected' if backend else 'offline', worktrees=states, publication_authorized=False)
    (out/'strategy-report.json').write_text(json.dumps(report,indent=2))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('projects','out','project','file','old','new','expected'): p.add_argument('--'+key,required=True)
    p.add_argument('--workers',type=int,default=4); p.add_argument('--model-workers',type=int,default=1); p.add_argument('--ollama',action='store_true'); p.add_argument('--port',type=int,default=11434)
    a=p.parse_args(); r=run(json.loads(Path(a.projects).read_text()),a.out,a.project,a.file,a.old,a.new,Path(a.expected).read_bytes(),a.workers,a.model_workers,(lambda m,p,s:chat(m,p,s,a.port)) if a.ollama else None); print(json.dumps(r,indent=2))

if __name__=='__main__': main()
