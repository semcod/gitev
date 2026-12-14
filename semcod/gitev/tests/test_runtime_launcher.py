import json
from gitev.runtime_launcher import main

def test_init_status(tmp_path,capsys):
    root=tmp_path/'root'; root.mkdir(); a=root/'a'; b=root/'b'; a.mkdir(); b.mkdir(); state=tmp_path/'state'
    args=['init','--root',str(root),'--source',str(a),'--target',str(b),'--state',str(state)]
    assert main(args)==0
    assert main(args)==2
    assert main(['status','--config',str(state/'runtime.json')])==0
    assert json.loads((state/'runtime.json').read_text())['publication_authorized'] is False

def test_overlap(tmp_path):
    a=tmp_path/'a'; b=tmp_path/'b'; a.mkdir(); b.mkdir()
    assert main(['init','--root',str(tmp_path),'--source',str(a),'--target',str(b),'--state',str(tmp_path/'state')])==2
