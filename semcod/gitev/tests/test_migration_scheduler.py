import unittest
from gitev.migration_scheduler import schedule

class SchedulerTest(unittest.TestCase):
    def fixture(self):
        def step(id,op,args,after=()): return dict(id=id,operation=op,arguments=args,after=list(after),execution_authorized=False)
        p=dict(schema='wellmanifest.refactoring/plan/v1',version=2,registry_revision='a'*64,steps=[step('a','observe.scan',{'project':'org/a'}),step('b','observe.scan',{'project':'org/b'}),step('move','refactor.move_symbol',{'source':'org/a/a.py','target':'org/b/b.py','symbol':'f'},['a','b'])])
        g=dict(schema='grapholog.graph.v1',snapshot_id='s',nodes=[dict(id='a',kind='project',label='org/a'),dict(id='c',kind='project',label='org/c'),dict(id='f',kind='symbol',project_id='a',path='a.py',symbol={'qualname':'f'}),dict(id='g',kind='symbol',project_id='c')],edges=[dict(id='e',kind='calls',source='g',target='f')])
        return p,g,{'org/a':{},'org/b':{}}
    def test_waves_and_consumer(self):
        p,g,m=self.fixture(); r=schedule(p,g,m)
        self.assertEqual(r['waves'][0]['steps'],['a','b']); self.assertTrue(r['waves'][1]['refresh_required_after'])
        self.assertIn('CONSUMER_OUTSIDE_SANDBOX',r['impacts']['move']['blockers']); self.assertFalse(r['execution_authorized']); self.assertEqual(r,schedule(p,g,m))
    def test_cycle(self):
        p,g,m=self.fixture(); p['steps'][0]['after']=['move']
        with self.assertRaises(ValueError): schedule(p,g,m)
    def test_scope(self):
        p,g,m=self.fixture(); p['steps'][0]['arguments']['project']='org/x'
        with self.assertRaises(ValueError): schedule(p,g,m)
    def test_conflict(self):
        p,g,m=self.fixture(); p['steps'][1]['arguments']['project']='org/a'
        self.assertEqual(schedule(p,g,m)['waves'][0]['steps'],['a'])
