import hashlib
import tempfile
import unittest
from pathlib import Path
from gitev.worktrees import git
from gitev.recipe_qualification import qualify

class QualificationTest(unittest.TestCase):
    def test_real_worktrees(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'repo'; root.mkdir(); git(root,'init'); git(root,'config','user.email','test@example.org'); git(root,'config','user.name','Test')
            positive='from old.core import run\n'; negative='from other import run\n'
            (root/'a.py').write_text(positive); (root/'b.py').write_text(negative)
            git(root,'add','.'); git(root,'commit','-m','baseline')
            examples=[{'id':str(i),'old_module':'old.core','new_module':'new.core','before':f'from old.core import f{i}\n','after':f'from new.core import f{i}\n','split':'train' if i<2 else 'holdout'} for i in range(3)]
            cases=[{'project':'org/repo','file':f,'expected_sha256':hashlib.sha256(t.encode()).hexdigest(),'negative':n} for f,t,n in [('a.py',positive.replace('old.core','new.core'),False),('b.py',negative,True)]]
            out=Path(tmp)/'session'; r=qualify({'org/repo':str(root)},out,examples,cases)
            self.assertEqual(r['status'],'static_worktree_candidate'); self.assertFalse(r['execution_authorized']); self.assertEqual((root/'a.py').read_text(),positive)
            self.assertEqual((out/'candidate/org/repo/a.py').read_text(),positive.replace('old.core','new.core'))
            cases[0]['expected_sha256']='0'*64
            r=qualify({'org/repo':str(root)},Path(tmp)/'failed',examples,cases)
            self.assertEqual(r['status'],'rejected')
