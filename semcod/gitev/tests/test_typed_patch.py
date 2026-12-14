import json
import tempfile
import unittest
from pathlib import Path
from gitev.typed_patch import validate, digest, run
from gitev.four_state import prepare

class PatchTests(unittest.TestCase):
    def test_validate(self):
        b=b'x = 1\n'; p={'before_sha256':digest(b),'old':'1','new':'2'}
        self.assertEqual(validate(json.dumps(p),b),b'x = 2\n')
        for change in ({'before_sha256':'bad'},{'new':'('},{'old':'missing'},{'path':'elsewhere'}):
            with self.assertRaises((ValueError,SyntaxError)): validate(json.dumps(p|change),b)
    def test_duplicate(self):
        with self.assertRaises(ValueError): validate('{"old":"a","old":"b"}',b'a')
    def test_loop(self):
        for apply, success in ((False,True),(True,True),(True,False)):
            with self.subTest(apply=apply,success=success), tempfile.TemporaryDirectory() as d:
                root=Path(d); a=root/'a'; b=root/'b'; a.mkdir(); b.mkdir(); (a/'x.py').write_text('x = 1\n'); out=root/'session'; prepare(a,b,out)
                candidate=out/'candidate/source/x.py'
                def probe(*args):
                    passed=success and candidate.read_text()=='x = 2\n'
                    return {s:{'diff':{'changes':[{'before':'pass','after':'pass' if passed else 'fail','classification':'stable' if passed else 'regression'}]}} for s in ('source','target')}
                def gen(*args,**kw): return {'content':json.dumps({'before_sha256':digest(candidate.read_bytes()),'old':'1','new':'2'})}
                r=run(out,'source','x.py','mock',apply=apply,generator=gen,probe=probe)
                self.assertEqual(r['status'],'proposal_only' if not apply else 'probes_passed' if success else 'repair_reverted')
                self.assertEqual(candidate.read_text(),'x = 2\n' if apply and success else 'x = 1\n')
                self.assertEqual((a/'x.py').read_text(),'x = 1\n')
