import ast, json, tempfile, subprocess, sys, hashlib, argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
p=argparse.ArgumentParser(); p.add_argument('--out',default='demo-output'); a=p.parse_args(); out=Path(a.out).resolve(); out.mkdir(parents=True,exist_ok=True)
root=Path(tempfile.mkdtemp(prefix='gitev-demo-')); src=root/'semcod/project-a'; dst=root/'semcod/parser'; src.mkdir(parents=True); dst.mkdir(parents=True)
frames=[]; events=[]; previous=[{},{}]; font=ImageFont.truetype('DejaVuSansMono.ttf',19); small=ImageFont.truetype('DejaVuSansMono.ttf',16)
def scan(r):
 d={}
 for f in sorted(r.glob('*.py')):
  t=f.read_text(); d[f.name]=hashlib.sha256(t.encode()).hexdigest()
  for n in ast.parse(t).body:
   if isinstance(n,ast.FunctionDef): d[f.name+'::'+n.name+'()']=ast.dump(n)
 return d
def capture(title, logs, model, policy, move=None, dashboard=False):
 global previous
 now=[scan(src),scan(dst)]; rows=[]
 for old,new in zip(previous,now):
  rows.append([( '+' if k not in old else '-' if k not in new else '~' if old[k]!=new[k] else ' ',k) for k in sorted(old.keys()|new.keys())])
 previous=now; events.append(dict(step=len(events)+1,title=title,rows=rows,logs=logs,model=model,policy=policy,move=move));
 for phase in range(5 if move else 1):
  im=Image.new('RGB',(1280,720),'#10151d'); d=ImageDraw.Draw(im)
  def txt(x,y,s,c='#d9e3ed',f=font): d.text((x,y),s,font=f,fill=c)
  def box(x,y,w,h,label): d.rounded_rectangle((x,y,x+w,y+h),radius=8,outline='#415368',width=2); txt(x+14,y+10,label,'#8bd5ff')
  txt(24,18,'GITEV / REFACTORING DEMO', '#8bd5ff'); txt(850,18,'LOCAL FIXTURE | MOCK LLM', '#ffcc80',small)
  txt(24,54,f'{len(events):02d}  {title}', '#ffffff');
  for i in range(2):
   x=24+i*628; box(x,92,604,300,['SOURCE  semcod/project-a','TARGET  semcod/parser'][i]);
   for j,(mark,key) in enumerate(rows[i]):
    label=key.replace('::',' / '); txt(x+16,138+j*24,mark+' '+label,{'+' :'#70df9a','-':'#ff7777','~':'#ffd166',' ':'#c5ced8'}[mark],small)
  if move:
   txt(395,354,'='*(phase*7+1)+'> '+move,'#70bfff',small)
  box(24,408,604,232,'RUNTIME / SENSORS'); box(652,408,604,232,'D1 / QWEN3.5 + POLICY')
  for j,line in enumerate(logs): txt(40,451+j*24,line[:59], '#ff7777' if 'FAIL' in line else '#d9e3ed',small)
  for j,line in enumerate(model+policy): txt(668,451+j*24,line[:59], '#ffcc80' if 'MOCK' in line else '#d9e3ed',small)
  d.rectangle((24,661,1256,670),fill='#263445'); d.rectangle((24,661,24+int(1232*len(events)/10),670),fill='#65b9ef'); txt(24,683,'F1 Dashboard  F2 Migration  F5 Diff  F9 Timeline   |   recorded demo', '#a6b6c8',small)
  frames.append((im,220 if move else 2100))
def test():
 r=subprocess.run([sys.executable,'-B','-c',"from client import run; assert run('  ABC ' ) == 'abc'; print('PASS: expected output abc')"],cwd=src,env={**__import__('os').environ,'PYTHONPATH':str(dst)},capture_output=True,text=True); return r.returncode,r.stdout.strip() or r.stderr.strip().splitlines()[-1].replace(str(root) + '/', '')
(src/'core.py').write_text('def parse(value):\n    return value.strip().lower()\n\ndef connect():\n    return True\n'); (src/'client.py').write_text('from core import parse\n\ndef run(value):\n    return parse(value)\n')
capture('Launch / configure',['source: semcod/project-a','target: semcod/parser','provider: localhost:11434'],['D1: d1:2b (MOCK)','Qwen: qwen3.5:4b (MOCK)'],['mode: deterministic first'])
capture('Inspect actual fixture on disk',[f'Files: {len(list(src.glob("*.py")))} source / 0 target','AST scan: 3 functions','SHA256 fingerprints captured'],['No inference needed'],['Scope: demo workspace only'])
rc,msg=test(); assert rc==0; capture('Baseline test',[msg],['No inference needed'],['Baseline: PASS'])
capture('Select extraction',['Candidate: core.py::parse','Consumer: client.py'],['D1 MOCK: select MOVE_FUNCTION','TOON: 0 move / 1 stop'],['DSL: preserve signature + behavior','Policy evaluation: simulated'])
(dst/'parser_core.py').write_text('def parse(value):\n    return value.strip().lower()\n'); (src/'core.py').write_text('def connect():\n    return True\n'); capture('Move function on disk',['Actual file writes completed','AST body unchanged'],['Deterministic extraction'],['Status: observed, not verified'],move='parse()')
rc,msg=test(); assert rc!=0; capture('Sensor detects regression',['FAIL: '+msg,'Consumer import still points to core'],['D1 MOCK: select repair'],['Promotion blocked (demo)'])
capture('Generate repair proposal',['Evidence: failing import','Proposed: from parser_core import parse'],['Qwen3.5 MOCK: import patch','No actual Ollama request'],['Patch not yet applied'])
(src/'client.py').write_text('from parser_core import parse\n\ndef run(value):\n    return parse(value)\n'); capture('Apply deterministic patch',['Actual client.py updated'],['Mock proposal applied by fixture'],['Local demo only'])
rc,msg=test(); assert rc==0; capture('Independent validation',[msg,'Baseline output == final output'],['No inference needed'],['PASS: one behavioral assertion','Not full contract qualification'])
capture('Finish / refresh inventory',['Actual AST rescan complete','Source: 2 functions / Target: 1','No publication or remote changes'],['D1 / Qwen: simulated'],['Demo complete; registry not published'])
frames[0][0].save(out/'gitev-demo.gif',save_all=True,append_images=[x[0] for x in frames[1:]],duration=[x[1] for x in frames],loop=0)
(out/'events.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in events)); print(root); print(out)
