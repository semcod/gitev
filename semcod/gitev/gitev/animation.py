"""Read-only two-tree refactoring observer; snapshots are observed, not plans."""
import argparse
import ast
import curses
import hashlib
import json
import os
import time
from pathlib import Path
from .animation_impact import enrich
from .grapholog_bridge import attach
from .live_graph import projection
from .animation_events import project as event_projection


def snapshot(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f'Not a directory: {root}')
    result = {}
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in {'__pycache__', 'node_modules', 'build', 'dist'} and not (Path(directory)/d).is_symlink())
        for name in sorted(files):
            p = Path(directory)/name
            if p.is_symlink() or not p.is_file(): continue
            rel = p.relative_to(root).as_posix()
            data = p.read_bytes()
            result[rel] = hashlib.sha256(data).hexdigest()
            if p.suffix != '.py': continue
            try: tree = ast.parse(data)
            except SyntaxError:
                result[rel+'::! syntax error'] = 'error'; continue
            def visit(nodes, prefix=''):
                for n in nodes:
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        key = prefix+n.name
                        result[rel+'::'+key] = hashlib.sha256(ast.dump(n, include_attributes=False).encode()).hexdigest()
                        if isinstance(n, ast.ClassDef): visit(n.body, key+'.')
            visit(tree.body)
    return result


def frame(previous, current):
    rows = []
    for old, new in zip(previous, current):
        rows.append([( ('+' if k not in old else '-' if k not in new else '~' if old[k]!=new[k] else ' '), k) for k in sorted(old.keys() | new.keys())])
    removed = {k:v for k,v in previous[0].items() if k not in current[0]}
    added = {k:v for k,v in current[1].items() if k not in previous[1]}
    moves = []
    for k,v in removed.items():
        matches = [a for a,b in added.items() if b==v and ('::' in a)==('::' in k)]
        if v!='error' and len(matches)==1 and list(removed.values()).count(v)==1 and list(previous[0].values()).count(v)==1 and v not in current[0].values():
            moves.append([k,matches[0]])
    return {'rows':rows,'move_candidates':moves,'timestamp':time.time()}


def safe(s):
    return ''.join(c if c.isprintable() else '?' for c in s)


def tree_rows(rows, collapsed=()):
    """Render directory hierarchy without treating inferred directories as changes."""
    nodes = {}
    for mark, key in rows:
        path, sep, symbol = key.partition('::')
        parts = path.split('/')
        for i in range(1, len(parts)):
            nodes.setdefault('/'.join(parts[:i])+'/', (' ', parts[i-1]+'/'))
        nodes[path if not sep else key] = (mark, symbol if sep else parts[-1])
    result = []
    for key in sorted(nodes, key=lambda k: k.replace('::', '/!')):
        if any(key != c and (key.startswith(c) if c.endswith('/') else key.startswith(c+'::')) for c in collapsed):
            continue
        mark, label = nodes[key]
        depth = key.rstrip('/').count('/') + int('::' in key)
        result.append((mark, key, '  '*depth + ('+ ' if key in collapsed else '|- ') + label))
    return result


def arrow(width, phase):
    width = max(3, width)
    pos = min(width-1, max(0, phase % width))
    return '='*pos + '>' + ' '*(width-pos-1)


def render(screen, f, labels, index, total, paused, offsets, collapsed, focus, phase):
    screen.erase(); h,w=screen.getmaxyx(); half=w//2
    def put(y,x,s,width,attr=0):
        if 0<=y<h-1 and 0<=x<w-1 and width>0:
            try: screen.addnstr(y,x,safe(s),min(width,w-x-1),attr)
            except curses.error: pass
    put(1,0,'Graph: '+f.get('grapholog',{}).get('status','historical / none')+' '+f.get('grapholog',{}).get('snapshot_id','')[:12],w)
    put(0,0,f'GITEV REFACTOR | frame {index+1}/{total} | '+('PAUSED' if paused else 'LIVE / REPLAY'),w)
    if h<12 or w<48:
        put(2,0,'Resize terminal (min 48x12)',w); screen.refresh(); return
    for side in range(2):
        x=side*half; put(2,x,('> ' if focus==side else '  ')+labels[side],half-1,curses.A_BOLD)
        moves={m[side] for m in f['move_candidates']}
        rows=tree_rows(f['rows'][side],collapsed[side])
        for i,(mark,key,label) in enumerate(rows[offsets[side]:offsets[side]+max(0,h-8)]):
            attr=curses.color_pair({'+':1,'-':2,'~':3}.get(mark,0))
            if key in moves: attr |= curses.A_BOLD
            hints=f.get('reference_hints',[{},{}])[side]
            gh=f.get('grapholog',{}).get('reference_hints',[{},{}])[side]
            if key in gh: label += ' [graph snapshot: '+','.join(gh[key])+']'; attr |= curses.A_UNDERLINE
            if key in hints: label += ' [ref? '+','.join(hints[key])+']'; attr |= curses.A_UNDERLINE
            if side==0 and key in f.get('planned_symbols',[]): label += ' [planned]'; attr |= curses.A_BOLD
            put(3+i,x,mark+' '+label,half-1,attr)
    if f['move_candidates']:
        a,b=f['move_candidates'][phase//max(3,w//3)%len(f['move_candidates'])]
        put(h-5,0,'Candidate (observed, not verified): '+a,w,curses.color_pair(4))
        put(h-4,0,arrow(w//3,phase)+' '+b,w,curses.color_pair(4))
    if f.get('bus_receipts'):
        receipt=f['bus_receipts'][-1]
        put(h-3,0,'PLAN receipt (not a move): '+receipt['plan_event_id']+' / '+receipt['log_event_id'],w)
    put(h-2,0,'Tab panel | Enter fold | Space pause | arrows step/scroll | +/- speed | q quit',w)
    screen.refresh()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--events'); p.add_argument('--trace'); p.add_argument('--graph-state'); p.add_argument('--grapholog-export'); p.add_argument('--grapholog-project',action='append',default=[]); p.add_argument('--plan-symbol',action='append',default=[],help='Source path::symbol to inspect before migration'); p.add_argument('--source'); p.add_argument('--target'); p.add_argument('--record'); p.add_argument('--replay'); p.add_argument('--interval',type=float,default=1); p.add_argument('--dump',action='store_true'); a=p.parse_args()
    if a.events and not a.trace: p.error('--events requires --trace')
    if not a.replay and not (a.source and a.target): p.error('source and target required')
    if a.interval<0.2: p.error('interval must be >= 0.2')
    if a.graph_state and a.grapholog_export: p.error("choose one graph source")
    if (a.grapholog_export or a.graph_state) and len(a.grapholog_project)!=2: p.error('two --grapholog-project labels required')
    labels=[a.source or 'SOURCE',a.target or 'TARGET']; frames=[]
    if a.replay:
        frames=[json.loads(line) for line in Path(a.replay).read_text().splitlines() if line.strip()]
        if not frames: p.error('empty replay')
    else:
        old=[snapshot(x) for x in labels]; frames=[enrich(frame(old,old),labels,a.plan_symbol)]
    def save(f):
        if a.grapholog_export: attach(f,a.grapholog_export,a.grapholog_project,a.plan_symbol)
        if a.graph_state and "grapholog" not in f: f["grapholog"]=projection(a.graph_state,a.grapholog_project,a.plan_symbol)
        if a.record:
            fd=os.open(a.record,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'a') as out: out.write(json.dumps(f)+'\n')
    if not a.replay:
        if a.events: frames[0]["bus_receipts"]=event_projection(a.events,a.trace)
        save(frames[0])
    if a.dump:
        print(json.dumps(frames,indent=2)); return
    def loop(s):
        nonlocal old
        s.timeout(100); curses.start_color()
        for i,c in enumerate((curses.COLOR_GREEN,curses.COLOR_RED,curses.COLOR_YELLOW,curses.COLOR_CYAN),1): curses.init_pair(i,c,curses.COLOR_BLACK)
        idx=focus=phase=0; offsets=[0,0]; collapsed=[set(),set()]; paused=False; interval=a.interval; last=time.monotonic()
        while True:
            render(s,frames[idx],labels,idx,len(frames),paused,offsets,collapsed,focus,phase)
            if not paused: phase+=1
            k=s.getch()
            if k==ord('q'): break
            if k==32: paused=not paused
            if k==curses.KEY_LEFT: idx=max(0,idx-1); paused=True
            if k==curses.KEY_RIGHT: idx=min(len(frames)-1,idx+1); paused=True
            if k==9: focus=1-focus
            if k==curses.KEY_UP: offsets[focus]=max(0,offsets[focus]-1)
            if k==curses.KEY_DOWN: offsets[focus]=min(max(0,len(tree_rows(frames[idx]['rows'][focus],collapsed[focus]))-1),offsets[focus]+1)
            if k in (10,13,curses.KEY_ENTER):
                rows=tree_rows(frames[idx]['rows'][focus],collapsed[focus])
                if offsets[focus]<len(rows):
                    key=rows[offsets[focus]][1]
                    if key in collapsed[focus]: collapsed[focus].remove(key)
                    else: collapsed[focus].add(key)
            if k==ord('+'): interval=max(.2,interval/1.5)
            if k==ord('-'): interval=min(10,interval*1.5)
            if time.monotonic()-last>=interval:
                last=time.monotonic()
                if not a.replay:
                    new=[snapshot(x) for x in labels]
                    graph = projection(a.graph_state,a.grapholog_project,a.plan_symbol) if a.graph_state else None
                    receipts=event_projection(a.events,a.trace) if a.events else None
                    if new!=old or (receipts is not None and receipts!=frames[-1].get("bus_receipts")) or (graph is not None and graph!=frames[-1].get("grapholog")):
                        f=enrich(frame(old,new),labels,a.plan_symbol)
                        if graph is not None: f["grapholog"]=graph
                        if receipts is not None: f["bus_receipts"]=receipts
                        frames.append(f); save(f); old=new
                        if not paused: idx=len(frames)-1
                elif not paused: idx=min(len(frames)-1,idx+1)
    old = locals().get('old')
    curses.wrapper(loop)

if __name__=='__main__': main()
