import sqlite3
import pytest
from gitev.architecture_history import append, history


def test_history(tmp_path):
    graph = dict(schema='grapholog.graph.v1', nodes=[], edges=[])
    db = tmp_path/'history.sqlite'
    key = append(db, graph, graph, graph)
    assert append(db, graph, graph, graph) == key
    assert len(history(db)['observations']) == 1
    changed = dict(graph, nodes=[dict(id='p',kind='project',label='org/repo'),dict(id='s',kind='symbol',project_id='p',path='a.py',symbol={'qualname':'f'})])
    append(db, graph, changed, changed)
    assert history(db)['observations'][1]['direction'] == 'improved'
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE observations SET checksum='bad' WHERE seq=1")
    with pytest.raises(ValueError):
        history(db)
