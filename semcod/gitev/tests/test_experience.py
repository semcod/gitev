import unittest
from gitev.experience import rank, URI

def event(i, passed=True, **kw):
    m=dict(schema='gitev.experience/v1',problem='import',environment='py311',verified=True,passed=passed,attempt_id=str(i),strategy='ast',evidence_urn='urn:test:evidence:'+str(i),duration_seconds=2)
    m.update(kw)
    return dict(kind='log',stage='completed',status='succeeded',uri=URI,metadata={'experience':m})

class ExperienceTests(unittest.TestCase):
    def test_rank(self):
        r=rank([event(1),event(2,False),event(1)],'import','py311')[0]
        self.assertEqual((r['attempts'],r['failures'],r['estimated_success']),(2,1,.5))
        self.assertFalse(r['authorized'])
    def test_conflict(self):
        self.assertEqual(rank([event(1),event(1,False)],'import','py311'),[])
    def test_unverified(self):
        self.assertEqual(rank([event(1,verified=False),event(2,environment='py312')],'import','py311'),[])
    def test_plan(self):
        e=event(1); e['kind']='intent'
        self.assertEqual(rank([e],'import','py311'),[])
    def test_invalid(self):
        self.assertEqual(rank([event(1,duration_seconds=float('nan')),event(2,passed='yes')],'import','py311'),[])
