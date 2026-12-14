from gitev.historical_replay import Recorder
from gitev.session_export import export
import pytest
from PIL import Image


def test_export(tmp_path):
    for side in ('baseline','candidate'):
        (tmp_path/side).mkdir(); (tmp_path/side/'a.py').write_text('def f(): return 1\n')
    r=Recorder(tmp_path); r.capture('initial <script>'); (tmp_path/'candidate'/'a.py').rename(tmp_path/'candidate'/'b.py'); r.capture('migration')
    out=export(tmp_path,tmp_path/'export',gif=True)
    assert '&lt;script&gt;' in (out/'frame-0000.svg').read_text()
    assert Image.open(out/'replay.gif').n_frames==2
    assert 'frame-0001.svg' in (out/'index.html').read_text()
    with pytest.raises(FileExistsError): export(tmp_path,out)
