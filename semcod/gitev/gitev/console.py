"""Unified read-only dashboard, migration and timeline in one terminal."""
import argparse
import curses
import json
import time
from collections import deque
from . import animation, tui, organization, diff_view
from .live_graph import projection
from .animation_events import project
from .dsl_view import PlanView
from .auto_view import route, comparison
from .multi_animation import MultiAnimation
from .performance import Metrics


class Session(tui.View):
    def __init__(self, trace, roots, graph_state=None, projects=(), planned=(), registry=None, target_architecture=None, dsl_plan=None, dsl_projects=(), sandbox=None, auto=False, multi=None):
        super().__init__(trace)
        self.roots = roots
        self.metrics = Metrics()
        self.multi = MultiAnimation(multi) if multi else None
        self.multi_index = -1
        self.graph_state, self.projects, self.planned = graph_state, projects, planned
        self.history = deque(maxlen=500)
        self.repair_rows = deque(maxlen=500)
        self.frames = deque(maxlen=200)
        self.old = None
        self.mode = 'dashboard'
        self.paused = False
        self.index = 0
        self.registry = registry
        self.target_architecture = target_architecture
        self.org_baseline = None
        self.org_view = None
        self.org_error = None
        self.dsl = PlanView(dsl_plan, roots, dsl_projects) if dsl_plan else None
        self.dsl_rows = []
        self.sandbox, self.auto = sandbox, auto
        self.four_rows, self.four_error = [], None

    def accept(self, event):
        if not super().accept(event):
            return False
        self.metrics.accept(event)
        self.history.append({k: tui.clean(event[k]) for k in ('timestamp','panel','message','plan_event_id','log_event_id') if k in event})
        kind = event.get("kind")
        if kind in ("REPAIR_DIFF_FORWARD", "REPAIR_DIFF_REVERSE", "REPAIR_DIFF_LINE"):
            self.repair_rows.append(tui.clean(event.get("message", "")))
            if self.auto: self.switch("repair", manual=False)
        if self.auto:
            mode = route(event)
            if mode and (mode != 'four-state' or self.sandbox) and (mode != 'dsl' or self.dsl):
                self.switch(mode, manual=False)
        return True

    def capture(self):
        if self.multi:
            self.multi.capture()
        if self.sandbox and self.mode == 'four-state':
            try:
                self.four_rows = comparison(self.sandbox); self.four_error = None
            except (OSError, ValueError, KeyError, TypeError) as e:
                self.four_rows = []; self.four_error = tui.clean(e)
        if self.registry:
            try:
                current = organization.load(self.registry)
                if self.org_baseline is None: self.org_baseline = current
                self.org_view = organization.compare(self.org_baseline, current, self.target_architecture)
                self.org_error = None
            except (OSError, ValueError, KeyError, TypeError) as e:
                self.org_view = None
                self.org_error = tui.clean(e)
        new = [animation.snapshot(p) for p in self.roots]
        if self.dsl: self.dsl_rows = self.dsl.rows(new)
        graph = projection(self.graph_state, self.projects, self.planned) if self.graph_state else {}
        if self.old == new and self.frames and self.frames[-1].get('grapholog') == graph:
            return
        f = animation.enrich(animation.frame(self.old or new, new), self.roots, self.planned)
        f['grapholog'] = graph
        self.frames.append(f)
        self.old = new
        self.index = len(self.frames)-1

    def switch(self, mode, manual=True):
        if mode not in ('dashboard','migration','timeline','organization','diff','dsl','four-state','repair','multi','performance'):
            raise ValueError('unknown view')
        self.mode = mode
        if manual: self.auto = False

    def dump(self):
        return dict(performance=self.metrics.report(),trace=self.trace, panels={k:list(v) for k,v in self.lines.items()}, timeline=list(self.history), frames=list(self.frames), organization=self.org_view, organization_error=self.org_error, dsl=self.dsl_rows, execution_authorized=False, mode=self.mode, auto=self.auto, four_state=self.four_rows, four_error=self.four_error, multi_frames=list(self.multi.frames) if self.multi else [])


def screen(s, session, tail, interval):
    s.keypad(True); s.timeout(100)
    try: curses.curs_set(0)
    except curses.error: pass
    if curses.has_colors():
        curses.start_color()
        for i,c in enumerate((curses.COLOR_GREEN,curses.COLOR_RED,curses.COLOR_YELLOW,curses.COLOR_CYAN),1):
            curses.init_pair(i,c,curses.COLOR_BLACK)
    diff_rows=[]; diff_side=0; last=0; focus=0; offsets=[0,0]; collapsed=[set(),set()]; phase=0; scroll=0
    while True:
        if not session.paused:
            try:
                tail.poll(session)
                if time.monotonic()-last>=interval:
                    session.capture(); last=time.monotonic()
            except (OSError,ValueError) as e:
                session.lines['logs'].append(tui.clean(e))
            phase+=1
        s.erase(); h,w=s.getmaxyx()
        def put(y,x,text,width):
            if 0<=y<h and 0<=x<w-1 and width>0:
                try: s.addnstr(y,x,tui.clean(text),min(width,w-x-1))
                except curses.error: pass
        if session.mode=='migration' and session.frames:
            animation.render(s,session.frames[session.index],session.roots,session.index,len(session.frames),session.paused,offsets,collapsed,focus,phase)
        else:
            put(0,0,'GITEV | '+session.mode.upper()+' | '+session.trace+' | '+('PAUSED' if session.paused else 'LIVE'),w)
            if session.mode=='dashboard':
                ph=max(1,(h-2)//2); pw=w//2
                for i,p in enumerate(tui.PANELS):
                    y=1+i//2*ph; x=i%2*pw
                    put(y,x,p.upper(),pw-1)
                    for j,line in enumerate(list(session.lines[p])[-max(0,ph-1):] if ph>1 else []): put(y+1+j,x,line,pw-1)
            elif session.mode=='four-state':
                if not session.four_rows: put(2,0,session.four_error or 'Waiting for sandbox snapshot',w)
                ph=max(1,(h-2)//2); pw=w//2
                for i,rows in enumerate(session.four_rows):
                    y=1+i//2*ph; x=i%2*pw
                    put(y,x,('SOURCE' if i<2 else 'TARGET')+' '+('BASELINE' if i%2==0 else 'CANDIDATE'),pw-1)
                    for j,(mark,key,label) in enumerate(rows[scroll:scroll+max(0,ph-1)]):
                        try: s.addnstr(y+1+j,x,tui.clean(mark+' '+label),max(0,pw-1),curses.color_pair({'+':1,'-':2,'~':3}.get(mark,0)) if curses.has_colors() else 0)
                        except curses.error: pass
            elif session.mode=='multi':
                rows=session.multi.rows(session.multi_index) if session.multi else ['Use --multi-sandbox']
                for j,line in enumerate(rows[scroll:scroll+max(0,h-2)]):
                    try: s.addnstr(j+1,0,tui.clean(line),max(0,w-1),curses.color_pair({'+':1,'-':2,'~':3,'>':4}.get(line[0],0)) if curses.has_colors() else 0)
                    except curses.error: pass
            elif session.mode=='performance':
                for j,line in enumerate(list(session.metrics.rows())[:max(0,h-2)]): put(j+1,0,line,w)
            elif session.mode=='dsl':
                rows=session.dsl_rows
                for j,row in enumerate(rows[scroll:scroll+max(0,h-3)]):
                    put(j+1,0, row['status']+' | '+row['step']+' | '+row['operation']+' | '+row['detail'],w)
            elif session.mode=='repair':
                put(1,0,'Recorded repair / reverse diff (not an execution control)',w)
                for j,line in enumerate(list(session.repair_rows)[-max(1,h-3):]):
                    try: s.addnstr(j+2,0,line,max(0,w-1),curses.color_pair(diff_view.color(line)) if curses.has_colors() else 0)
                    except curses.error: pass
            elif session.mode=='diff':
                put(1,0,'LIVE Git HEAD vs working tree | '+str(session.roots[diff_side])+' | tracked only',w)
                for j,line in enumerate(diff_rows[scroll:scroll+max(0,h-3)]):
                    try:
                        s.addnstr(j+2,0,tui.clean(line),max(0,w-1),curses.color_pair(diff_view.color(line)) if curses.has_colors() else 0)
                    except curses.error: pass
            elif session.mode=='organization':
                rows=list(organization.lines(session.org_view)) if session.org_view else [session.org_error or 'Use --registry to enable organization view']
                for j,line in enumerate(rows[scroll:scroll+max(0,h-2)]): put(j+1,0,line,w)
            elif session.mode=='timeline':
                rows=list(session.history); end=max(0,len(rows)-scroll)
                for j,row in enumerate(rows[max(0,end-max(0,h-3)):end]):
                    put(j+1,0,' | '.join(row.get(k,'') for k in ('timestamp','panel','message','plan_event_id','log_event_id')),w)
        put(h-1,0,'F1 Dashboard | F2 Migration | F3 Multi | F4 Organization | F5 Diff | F6 Repair | F7 DSL | F8 Metrics | F9 Timeline | F10 Four-state | A Auto | Space Pause | Q Quit',w); s.refresh()
        k=s.getch()
        if k in (ord('q'),ord('Q')): return
        if k in (curses.KEY_F1,ord('1')): session.switch('dashboard')
        if k in (curses.KEY_F2,ord('2')): session.switch('migration')
        if k in (curses.KEY_F3,ord('3')): session.switch('multi'); scroll=0
        if session.mode=='multi' and session.multi:
            if k==curses.KEY_LEFT: session.multi_index=max(-len(session.multi.frames),session.multi_index-1); scroll=0
            if k==curses.KEY_RIGHT: session.multi_index=min(-1,session.multi_index+1); scroll=0
            if k==curses.KEY_UP: scroll=max(0,scroll-1)
            if k==curses.KEY_DOWN: scroll=min(len(session.multi.rows(session.multi_index))-1,scroll+1)
        if k in (curses.KEY_F7,ord('7')): session.switch('dsl'); scroll=0
        if session.mode=='dsl':
            if k==curses.KEY_UP: scroll=max(0,scroll-1)
            if k==curses.KEY_DOWN: scroll=min(max(0,len(session.dsl_rows)-1),scroll+1)
        if k in (curses.KEY_F8,ord('8')): session.switch('performance')
        if k in (curses.KEY_F9,ord('9')): session.switch('timeline')
        if k in (curses.KEY_F4,ord('4')): session.switch('organization'); scroll=0
        if k in (curses.KEY_F5,ord('5')):
            session.switch('diff'); scroll=0; diff_rows=diff_view.read_diff(session.roots[diff_side])
        if session.mode=='diff':
            if k==9:
                diff_side=1-diff_side; scroll=0; diff_rows=diff_view.read_diff(session.roots[diff_side])
            if k==ord('r'):
                diff_rows=diff_view.read_diff(session.roots[diff_side]); scroll=0
            if k==curses.KEY_UP: scroll=max(0,scroll-1)
            if k==curses.KEY_DOWN: scroll=min(max(0,len(diff_rows)-1),scroll+1)
        if session.mode=='organization':
            if k==curses.KEY_UP: scroll=max(0,scroll-1)
            if k==curses.KEY_DOWN and session.org_view: scroll=min(len(list(organization.lines(session.org_view)))-1,scroll+1)
        if k==curses.KEY_F10: session.switch('four-state'); scroll=0
        if k in (curses.KEY_F6,ord('6')): session.switch('repair')
        if k==ord('a'): session.auto=True
        if session.mode=='four-state':
            if k==curses.KEY_UP: scroll=max(0,scroll-1)
            if k==curses.KEY_DOWN: scroll=min(max(0,max(map(len,session.four_rows),default=1)-1),scroll+1)
        if k==32: session.paused=not session.paused
        if session.mode=='timeline':
            if k==curses.KEY_UP: scroll=min(max(0,len(session.history)-1),scroll+1)
            if k==curses.KEY_DOWN: scroll=max(0,scroll-1)
        if session.mode=='migration' and session.frames:
            if k==9: focus=1-focus
            if k==curses.KEY_LEFT: session.paused=True; session.index=max(0,session.index-1)
            if k==curses.KEY_RIGHT: session.paused=True; session.index=min(len(session.frames)-1,session.index+1)
            if k==curses.KEY_UP: offsets[focus]=max(0,offsets[focus]-1)
            if k==curses.KEY_DOWN: offsets[focus]=min(max(0,len(animation.tree_rows(session.frames[session.index]['rows'][focus],collapsed[focus]))-1),offsets[focus]+1)
            if k in (10,13,curses.KEY_ENTER):
                rows=animation.tree_rows(session.frames[session.index]['rows'][focus],collapsed[focus])
                if offsets[focus]<len(rows):
                    key=rows[offsets[focus]][1]
                    if key in collapsed[focus]: collapsed[focus].remove(key)
                    else: collapsed[focus].add(key)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('events','trace','source','target'): p.add_argument('--'+key,required=True)
    p.add_argument('--graph-state'); p.add_argument('--grapholog-project',action='append',default=[]); p.add_argument('--plan-symbol',action='append',default=[])
    p.add_argument('--interval',type=float,default=1); p.add_argument('--dump',action='store_true')
    p.add_argument('--dsl-plan'); p.add_argument('--dsl-project',action='append',default=[])
    p.add_argument('--registry'); p.add_argument('--target-architecture')
    p.add_argument('--multi-sandbox'); p.add_argument('--sandbox'); p.add_argument('--visualization',choices=['auto','dashboard','four-state'],default='dashboard')
    a=p.parse_args()
    if not .2<=a.interval<=60: p.error('interval must be 0.2..60')
    if a.graph_state and len(a.grapholog_project)!=2: p.error('two project labels required')
    session=Session(a.trace,[a.source,a.target],a.graph_state,a.grapholog_project,a.plan_symbol,a.registry,json.load(open(a.target_architecture)) if a.target_architecture else None,json.load(open(a.dsl_plan)) if a.dsl_plan else None,a.dsl_project,a.sandbox,a.visualization=='auto',a.multi_sandbox)
    if a.visualization=='four-state': session.switch('four-state')
    tail=tui.Tail(a.events)
    if a.dump:
        tail.poll(session); session.capture(); print(json.dumps(session.dump(),indent=2)); return
    curses.wrapper(screen,session,tail,a.interval)

if __name__=='__main__': main()
