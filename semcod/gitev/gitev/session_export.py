"""Offline rendering of verified replay projections; never executes repository code."""
import argparse
from html import escape
from pathlib import Path
from .historical_replay import load

WIDTH, HEIGHT = 1200, 720
COLORS = {'+':'#65d99b','-':'#ff8585','~':'#f4cb70'}


def lines(frame, total):
    v = frame['view']
    yield 24, 30, f"GITEV | REPLAY {frame['index']+1}/{total} | {frame['stage']}", '#ffffff'
    panes = [v['source'], v['target'], [(' ','',s) for s in v['decisions']], [(' ','',s) for s in v['logs']]]
    for i, (title, rows) in enumerate(zip(('SOURCE / BASELINE','TARGET / CANDIDATE','D1 / QWEN / DSL','LOGS / SENSORS'),panes)):
        x,y = 24+i%2*590, 75+i//2*290
        yield x,y,title,'#8fb9ff'
        selected = rows[:11] if i<2 else rows[-11:]
        for j,(mark,_,label) in enumerate(selected):
            yield x,y+24+j*21, (mark+' '+str(label))[:62], COLORS.get(mark,'#d7e0ec')
        if len(rows)>11: yield x,y+265,f'{len(rows)-11} additional rows omitted','#a0aec0'
    if v['moves']:
        yield 24,665,('MOVE CANDIDATE: '+' => '.join(v['moves'][-1]))[:120],'#65d99b'
    yield 24,695,'OFFLINE REPLAY | OBSERVED PROJECTIONS | NO EXECUTION AUTHORITY','#a0aec0'


def svg(frame,total):
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">', '<rect width="100%" height="100%" fill="#101820"/>']
    for x,y,s,c in lines(frame,total):
        s=''.join(ch if ch.isprintable() else ' ' for ch in s)
        parts.append(f'<text x="{x}" y="{y}" fill="{c}" font-family="monospace" font-size="14">{escape(s)}</text>')
    return ''.join(parts)+'</svg>'


def export(session,out, duration=800, gif=False):
    if not 100<=duration<=10000: raise ValueError('duration outside limits')
    frames=load(Path(session)/'replay.jsonl')
    if len(frames)>500: raise ValueError('too many frames')
    out=Path(out); out.mkdir(parents=True,exist_ok=False)
    names=[]
    for i,f in enumerate(frames):
        name=f'frame-{i:04d}.svg'; names.append(name)
        (out/name).write_text(svg(f,len(frames)),encoding='utf8')
    # Only generated filenames enter the script, never replay text.
    import json
    (out/'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>GitEv replay</title><style>body{background:#101820;color:white;font:16px sans-serif;text-align:center}img{width:min(100%,1200px)}button,input{margin:8px}</style><h1>GitEv offline replay</h1><img id="view" alt="Replay frame"><div><button id="prev">Previous</button><button id="play">Play / pause</button><button id="next">Next</button><input id="seek" type="range" min="0" step="1"><span id="count"></span></div><script>const files='''+json.dumps(names)+''';let i=0,t=null;const $=id=>document.getElementById(id);function show(n){i=Math.max(0,Math.min(files.length-1,n));$('view').src=files[i];$('seek').value=i;$('count').textContent=(i+1)+' / '+files.length} $('seek').max=files.length-1;$('seek').oninput=e=>show(+e.target.value);$('prev').onclick=()=>show(i-1);$('next').onclick=()=>show(i+1);$('play').onclick=()=>{if(t){clearInterval(t);t=null}else{t=setInterval(()=>show((i+1)%files.length),'''+str(duration)+''')}};show(0)</script>''',encoding='utf8')
    if gif:
        from PIL import Image, ImageDraw, ImageFont
        font=ImageFont.load_default(size=14)
        images=[]
        for f in frames:
            im=Image.new('RGB',(WIDTH,HEIGHT),'#101820'); draw=ImageDraw.Draw(im)
            for x,y,s,c in lines(f,len(frames)): draw.text((x,y-14),s,fill=c,font=font)
            images.append(im.convert('P',palette=Image.Palette.ADAPTIVE))
        images[0].save(out/'replay.gif',save_all=True,append_images=images[1:],duration=duration,loop=0)
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--session',required=True); p.add_argument('--out',required=True); p.add_argument('--duration',type=int,default=800); p.add_argument('--gif',action='store_true'); a=p.parse_args(); export(a.session,a.out,a.duration,a.gif)

if __name__=='__main__': main()
