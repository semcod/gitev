import sqlite3
import pytest
from gitev.ast_cache import SymbolCache
from gitev.distributed_cache import export_cache, import_cache, digest


def test_exchange(tmp_path):
    with sqlite3.connect(tmp_path/'a.db') as a, sqlite3.connect(tmp_path/'b.db') as b:
        source='def parse(x):\n    return x + 1\n'
        cache=SymbolCache(a); expected=cache(source); cache.flush()
        bundle=export_cache(a)
        with pytest.raises(ValueError): import_cache(b,bundle)
        assert import_cache(b,bundle,trusted=True)['inserted']==1
        assert import_cache(b,bundle,trusted=True)['reused']==1
        other=SymbolCache(b)
        assert other(source)==expected and other.hits==1 and other.misses==0
        bundle['entries'][0]['symbols']['fake']='bad'
        with pytest.raises(ValueError): import_cache(b,bundle,trusted=True)
        bundle['sha256']=digest({k:v for k,v in bundle.items() if k!='sha256'})
        with pytest.raises(ValueError): import_cache(b,bundle,trusted=True)
        assert SymbolCache(b)(source)==expected
