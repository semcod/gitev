"""Read-only multi-repository snapshot animation; matches are not proof of moves."""
from pathlib import Path
from collections import defaultdict, deque
import json
import re
from .animation import snapshot

class MultiAnimation:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.projects = sorted(json.loads((self.root/'multi-manifest.json').read_text()))
        if any(not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+', p) or p.split('/')[1] in ('.','..') for p in self.projects):
            raise ValueError('invalid project ID')
        self.previous = self.scan()
        self.frames = deque(maxlen=200)
        self.frames.append({'changes': [], 'moves': [], 'projects': self.projects})

    def scan(self):
        result = {}
        for p in self.projects:
            path = self.root/'candidate'/p
            if path.resolve() != path or not path.is_dir():
                raise ValueError('missing or redirected candidate: '+p)
            result.update({(p,k):v for k,v in snapshot(path).items()})
        return result

    def capture(self):
        current = self.scan(); old = self.previous
        if current == old: return
        removed = old.keys()-current.keys(); added = current.keys()-old.keys()
        changes = [(mark,*k) for mark,keys in (('-',removed),('+',added),('~',{k for k in old.keys() & current.keys() if old[k]!=current[k]})) for k in sorted(keys)]
        before,after = defaultdict(list),defaultdict(list)
        for k,v in old.items(): before[('::' in k[1],v)].append(k)
        for k,v in current.items(): after[('::' in k[1],v)].append(k)
        moves=[]
        for k in sorted(removed):
            sig=('::' in k[1],old[k]); targets=after[sig]
            if len(before[sig])==len(targets)==1 and targets[0] in added and k[0]!=targets[0][0] and old[k]!='error':
                moves.append({'source':list(k),'target':list(targets[0]),'status':'OBSERVED_MATCH'})
        self.frames.append({'changes':changes,'moves':moves,'projects':self.projects})
        self.previous=current

    def rows(self, index=-1):
        f=self.frames[index]
        return ['OBSERVED SNAPSHOT DIFF | NOT VERIFIED'] + ['> '+ '/'.join(m['source'])+' => '+ '/'.join(m['target']) for m in f['moves']] + [mark+' '+p+'/'+k for mark,p,k in f['changes']] + ['  '+p for p in f['projects']]
