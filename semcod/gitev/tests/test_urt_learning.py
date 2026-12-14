import unittest
from gitev.urt_learning import correlate,digest,URI

def fixture(i,split):
    p={'problem':'import','environment':'py311','strategy':'qwen3:4b','before':{'unit':'pass'},'after':{'unit':'pass'},'duration_seconds':1,'attempt_id':str(i),'example':{'old_module':'old.core','new_module':'new.core','before':f'from old.core import f{i}\n','after':f'from new.core import f{i}\n','split':split}}
    refs={role:f'{i}-{role}' for role in ('decision','patch','sensor')}
    base={'kind':'log','stage':'completed','status':'succeeded'}
    rows=[dict(base,event_id=ref,metadata={'gitev_evidence':{'role':role,'attempt_id':str(i),'payload_sha256':digest(p)}}) for role,ref in refs.items()]
    rows.append(dict(base,event_id=f'{i}-result',uri=URI,metadata={'gitev_learning':{'refs':refs,'payload':p,'sha256':digest(p)}}))
    return rows

class TestLearning(unittest.TestCase):
    def test_replay(self):
        rows=fixture(1,'train')+fixture(2,'train')+fixture(3,'holdout')
        r=correlate(rows+rows,'import','py311')
        self.assertEqual(r['ranking'][0]['attempts'],3)
        self.assertEqual(r['recipe_candidates'][0]['status'],'replay_candidate')
        self.assertFalse(r['execution_authorized'])
    def test_missing(self):
        r=correlate(fixture(1,'train')[1:],'import','py311')
        self.assertEqual(r['rejected'],1); self.assertFalse(r['ranking'])
    def test_tamper(self):
        rows=fixture(1,'train'); rows[-1]['metadata']['gitev_learning']['payload']['duration_seconds']=5
        self.assertFalse(correlate(rows,'import','py311')['ranking'])
