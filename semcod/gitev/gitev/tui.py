"""Read-only four-pane console for sanitized, local JSONL event projections."""
import argparse
import curses
import json
import time
from collections import deque
from pathlib import Path

PANELS = ('architecture', 'logs', 'models', 'policy')

def clean(value):
    return ''.join(c if c.isprintable() else ' ' for c in str(value))[:2000]

class View:
    def __init__(self, trace=None):
        self.trace = trace
        self.lines = {p: deque(maxlen=500) for p in PANELS}
    def accept(self, event):
        if not isinstance(event, dict) or event.get('panel') not in PANELS:
            return False
        if self.trace and event.get('trace_id') != self.trace:
            return False
        if not isinstance(event.get('message'), str):
            return False
        p = event['panel']
        self.lines[p].append(clean(event.get('trace_id', '?')) + ' | ' + clean(event['message']))
        return True

class Tail:
    def __init__(self, path):
        self.path = Path(path); self.offset = 0; self.identity = None
    def poll(self, view):
        try:
            with self.path.open('rb') as f:
                import os
                s = os.fstat(f.fileno()); identity = (s.st_dev, s.st_ino)
                if identity != self.identity or s.st_size < self.offset:
                    self.offset = 0; self.identity = identity
                f.seek(self.offset)
                for _ in range(200):
                    line = f.readline(65537)
                    if not line: break
                    if len(line) > 65536:
                        raise ValueError('oversized event; rotate projection')
                    if not line.endswith(b'\n'): break
                    self.offset = f.tell()
                    try: view.accept(json.loads(line))
                    except (ValueError, UnicodeError): view.lines['logs'].append('Invalid JSONL event')
        except FileNotFoundError: pass


def screen(stdscr, path, trace):
    view = View(trace); tail = Tail(path); paused = False; focus = 0
    stdscr.timeout(200)
    try: curses.curs_set(0)
    except curses.error: pass
    while True:
        if not paused:
            try: tail.poll(view)
            except (OSError, ValueError) as e: view.lines['logs'].append(clean(e))
        stdscr.erase(); h,w = stdscr.getmaxyx()
        def put(y,x,s,n):
            if n > 0 and 0 <= y < h and 0 <= x < w:
                try: stdscr.addnstr(y,x,s,min(n,w-x-1))
                except curses.error: pass
        put(0,0,'GITEV | READ ONLY | '+('PAUSED' if paused else 'LIVE')+' | '+(trace or 'all traces'),w-1)
        if h >= 12 and w >= 48:
            ph=(h-2)//2; pw=w//2
            for i,p in enumerate(PANELS):
                y=1+(i//2)*ph; x=(i%2)*pw
                put(y,x,('> ' if i==focus else '  ')+p.upper(),pw-1)
                put(y+1,x,'-'*(pw-2),pw-1)
                for j,line in enumerate(list(view.lines[p])[-max(1,ph-2):]): put(y+2+j,x,line,pw-1)
        else: put(2,0,'Resize terminal (min 48x12)',w-1)
        put(h-1,0,'1-4 Focus | Space Pause | R Replay | Q Quit',w-1)
        stdscr.refresh(); key=stdscr.getch()
        if key in (ord('q'),ord('Q')): return
        if key==32: paused=not paused
        if key in range(49,53): focus=key-49
        if key in (ord('r'),ord('R')): view=View(trace); tail=Tail(path)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--events',required=True); p.add_argument('--trace'); p.add_argument('--dump',action='store_true'); a=p.parse_args()
    if a.dump:
        v=View(a.trace); t=Tail(a.events); t.poll(v); print(json.dumps({k:list(x) for k,x in v.lines.items()},indent=2)); return
    curses.wrapper(screen,a.events,a.trace)

if __name__=='__main__': main()
