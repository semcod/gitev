from gitev.live_refactor import Dashboard
from gitev.live import Events
from gitev.tui import Tail

def test_live_projection(tmp_path):
    for side in ('baseline','candidate'):
        (tmp_path/side/'org/a').mkdir(parents=True)
        (tmp_path/side/'org/b').mkdir(parents=True)
    src=tmp_path/'baseline/org/a/core.py'; src.write_text('def parse(x):\n    return x+1\n')
    dst=tmp_path/'candidate/org/b/core.py'; dst.write_text(src.read_text())
    events=Events(tmp_path/'events.jsonl','refactor-001'); events.emit('policy','DSL START'); events.emit('logs','PASS')
    v=Dashboard(tmp_path); Tail(events.path).poll(v); d=v.capture()
    assert ['org/a/core.py::parse','org/b/core.py::parse'] in d['moves']
    assert any(r[0]=='-' and r[1].endswith('::parse') for r in d['source'])
    assert any(r[0]=='+' and r[1].endswith('::parse') for r in d['target'])
    assert 'DSL START' in d['decisions'][0] and 'PASS' in d['logs'][0]
