"""Read-only live baseline/candidate dashboard for a recipe session."""
import argparse
import curses
import json
from pathlib import Path
from . import animation, tui

class Dashboard(tui.View):
    def __init__(self, root):
        super().__init__('refactor-001')
        self.root = Path(root)
    def capture(self):
        before, after = [animation.snapshot(self.root / p) for p in ('baseline', 'candidate')]
        f = animation.frame([before, before], [before, after])
        removed = {k: v for k,v in before.items() if k not in after and '::' in k}
        added = {k: v for k,v in after.items() if k not in before and '::' in k}
        moves = [[k,a] for k,v in removed.items() for a,b in added.items() if v == b and v != 'error' and list(removed.values()).count(v)==1 and list(added.values()).count(v)==1]
        rows = f['rows'][1]
        return {'source': animation.tree_rows([( '-' if k not in after else '~' if after[k]!=v else ' ',k) for k,v in before.items()]), 'target': animation.tree_rows([(m,k) for m,k in rows if m!='-']), 'moves':moves, 'decisions':list(self.lines['models'])+list(self.lines['policy']), 'logs':list(self.lines['logs'])+list(self.lines['architecture'])}

def screen(s, root):
    view=Dashboard(root); tail=tui.Tail(Path(root)/'events.jsonl'); paused=False; focus=0; offsets=[0]*4; data=None
    s.keypad(True); s.timeout(500)
    if curses.has_colors():
        curses.start_color()
        for i,c in enumerate((curses.COLOR_GREEN,curses.COLOR_RED,curses.COLOR_YELLOW),1): curses.init_pair(i,c,curses.COLOR_BLACK)
    while True:
        error=''
        if not paused:
            try: tail.poll(view); data=view.capture()
            except (OSError,ValueError) as e: error=tui.clean(e); data=None
        s.erase(); h,w=s.getmaxyx()
        def put(y,x,msg,n,attr=0):
            if n>0 and y<h and x<w-1:
                try: s.addnstr(y,x,tui.clean(msg),min(n,w-x-1),attr)
                except curses.error: pass
        put(0,0,'GITEV | READ ONLY | '+('PAUSED' if paused else 'LIVE')+' | '+error,w-1)
        if data and h>=14 and w>=60:
            ph=(h-3)//2; pw=w//2
            panes=[data['source'],data['target'],[(' ','',x) for x in data['decisions']],[(' ','',x) for x in data['logs']]]
            for i,rows in enumerate(panes):
                y=1+i//2*ph; x=i%2*pw
                put(y,x,('> ' if focus==i else '')+('SOURCE / BASELINE','TARGET / CANDIDATE','D1 / QWEN / DSL','LOGS / SENSORS / URTLOG')[i],pw-1,curses.A_BOLD)
                start=min(offsets[i],max(0,len(rows)-1)) if i<2 else max(0,len(rows)-(ph-1)-offsets[i])
                for j,(mark,_,label) in enumerate(rows[start:start+ph-1]):
                    color={'+':1,'-':2,'~':3}.get(mark,0)
                    put(y+j+1,x,mark+' '+label,pw-1,curses.color_pair(color) if color and curses.has_colors() else 0)
            if data['moves']: put(h-2,0,'MOVE CANDIDATE: '+' => '.join(data['moves'][-1]),w-1)
        else: put(2,0,'Waiting for snapshots or resize to 60x14',w-1)
        put(h-1,0,'1-4 Focus | Up/Down Scroll | Space Pause | R Reload | Q Quit',w-1); s.refresh(); k=s.getch()
        if k in (ord('q'),ord('Q')): return
        if k==32: paused=not paused
        if 49<=k<=52: focus=k-49
        if k==curses.KEY_DOWN: offsets[focus]=max(0,offsets[focus]+(1 if focus<2 else -1))
        if k==curses.KEY_UP: offsets[focus]=max(0,offsets[focus]+(-1 if focus<2 else 1))
        if k in (ord('r'),ord('R')): view=Dashboard(root); tail=tui.Tail(Path(root)/'events.jsonl'); paused=False; offsets=[0]*4

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--session',required=True); p.add_argument('--dump',action='store_true'); a=p.parse_args()
    if a.dump:
        v=Dashboard(a.session); t=tui.Tail(Path(a.session)/'events.jsonl')
        while True:
            old=t.offset; t.poll(v)
            if t.offset==old: break
        print(json.dumps(v.capture(),indent=2)); return
    curses.wrapper(screen,a.session)
