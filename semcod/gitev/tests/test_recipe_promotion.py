import hashlib
import pytest
from gitev.recipe_promotion import promote
from gitev.experience_qualification import qualify
from gitev.worktrees import git
from test_urt_learning import fixture


def test_promotion(tmp_path):
    root=tmp_path/'repo'; root.mkdir(); git(root,'init'); git(root,'config','user.email','test@example.org'); git(root,'config','user.name','Test')
    data=b'from old.core import fresh\n'; (root/'core.py').write_bytes(data)
    git(root,'add','.'); git(root,'commit','-m','baseline')
    rows=fixture(1,'train')+fixture(2,'train')+fixture(3,'holdout')
    recipe=qualify(rows,'import','py311')['candidates'][0]['recipe_sha256']
    args=(rows,'import','py311',recipe,'org/repo',root,'core.py')
    with pytest.raises(ValueError): promote(*args,'0'*64,tmp_path/'bad')
    out=tmp_path/'out'; r=promote(*args,hashlib.sha256(data).hexdigest(),out)
    assert (out/'candidate/org/repo/core.py').read_text()=='from new.core import fresh\n'
    assert (root/'core.py').read_bytes()==data
    assert not r['execution_authorized'] and not r['registry_qualified']
    assert not git(root,'status','--porcelain')
