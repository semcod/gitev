"""Reproducible fixture replay, not a production migration or live LLM test."""
import argparse, json, os, subprocess, sys
from pathlib import Path
from .decision import MODEL
from .model_authorization import DEFAULT_PROFILE
from .multi_repo import prepare
from .multi_animation import MultiAnimation
from .typed_patch import validate, digest
from .repair_loop import rewrite
from .live import Events
from .repair_animation import emit_diff


def run(out):
    out=Path(out).resolve(); out.mkdir(parents=True,exist_ok=False)
    originals=out/'originals'; projects={}
    for name in ('project-a','parser','consumer'):
        p=originals/name; p.mkdir(parents=True); projects['semcod/'+name]=p
    (originals/'project-a/core.py').write_text('def parse(value):\n    return value.strip().lower()\n\ndef connect():\n    return True\n')
    (originals/'consumer/client.py').write_text('from core import parse\n\ndef run(value):\n    return parse(value)\n')
    (originals/'parser/parser_core.py').write_text('')
    session=out/'session'; prepare(projects,session); anim=MultiAnimation(session); ev=Events(session/'events.jsonl','refactor-001'); frames=[]
    def capture(title,detail):
        anim.capture(); frames.append({'title':title,'detail':detail,'tree':[[p,k] for p,k in sorted(anim.scan())], 'changes':anim.frames[-1]['changes'] if len(frames)==0 or anim.frames[-1] is not capture.last else [],'moves':anim.frames[-1]['moves'] if anim.frames[-1] is not capture.last else []}); capture.last=anim.frames[-1]
        ev.emit('logs',title+' | '+detail)
    capture.last=None
    def probe(phase):
        roots=[session/phase/k for k in projects]; env={**os.environ,'PYTHONPATH':os.pathsep.join(map(str,roots))}
        r=subprocess.run([sys.executable,'-B','-c',"from client import run; assert [run(x) for x in (' ABC ',' X ','')] == ['abc','x','']"],cwd=out,env=env,capture_output=True,text=True,timeout=10)
        message = (r.stderr.strip().splitlines() or ['3 assertions passed'])[-1]
        return r.returncode == 0, message.replace(str(out) + os.sep, '')
    generator, = DEFAULT_PROFILE['generators']
    capture('Configure source / target / consumer', f'{MODEL} | {generator} | MOCK models')
    capture('Inspect disk','Actual multi_repo.prepare and AST snapshots')
    ok,msg=probe('baseline'); assert ok; capture('Baseline PASS',msg)
    capture('D1 selects extraction (MOCK)','Move parse; preserve signature and behavior')
    base=session/'candidate/semcod'; src=base/'project-a/core.py'; dst=base/'parser/parser_core.py'; client=base/'consumer/client.py'
    dst.write_text(src.read_text().split('\n\ndef connect')[0]+'\n'); src.write_text('def connect():\n    return True\n'); capture('Move parse() on disk','Actual writes; observed match only')
    ok,msg=probe('candidate'); assert not ok; capture('Regression FAIL',msg)
    old=client.read_bytes(); bad=validate(json.dumps({'before_sha256':digest(old),'old':'from core import parse','new':'from missing_module import parse'}),old)
    capture(f'{generator} proposal (MOCK)','Typed patch validated for syntax')
    client.write_bytes(bad); emit_diff(ev,old,bad,'consumer','client.py','REPAIR_DIFF_FORWARD'); ok,msg=probe('candidate'); assert not ok; capture('Patch FAIL',msg)
    client.write_bytes(old); emit_diff(ev,bad,old,'consumer','client.py','REPAIR_DIFF_REVERSE'); capture('Rollback completed','Actual original candidate bytes restored')
    fixed,count=rewrite(old.decode(),'core','parser_core'); assert count==1; client.write_text(fixed); capture('Deterministic repair','Existing AST rewrite applied')
    ok,msg=probe('candidate'); assert ok; capture('Integration PASS',msg)
    assert all((originals/name/file).read_bytes()==(session/'baseline'/('semcod/'+name)/file).read_bytes() for name,file in [('project-a','core.py'),('parser','parser_core.py'),('consumer','client.py')]); capture('Final report','Originals unchanged | publication blocked | no native Docker/Ollama')
    (out/'frames.json').write_text(json.dumps(frames,indent=2)); return frames


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out',required=True); a=p.parse_args(); run(a.out)

if __name__=='__main__': main()
