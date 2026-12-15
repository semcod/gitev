import os
import socket
import threading
from gitev.authorization_broker import handle, send, receive
from gitev.mesh_auth import sign


def test_broker(tmp_path):
    key = b'x'*32
    grant = sign({'binding':'a'*64,'nonce':'b'*64},key,'operator','recipe-executor','execution-grant')
    def call(uid, binding='a'*64):
        a,b = socket.socketpair()
        with a,b:
            t = threading.Thread(target=handle,args=(b,{'operator':key},tmp_path/'db',uid))
            t.start()
            send(a,{'envelope':grant,'binding':binding})
            result = receive(a)
            t.join()
            return result['status']
    assert call(os.getuid()+1) == 'blocked'
    assert call(os.getuid(),'c'*64) == 'blocked'
    assert call(os.getuid()) == 'accepted'
    assert call(os.getuid()) == 'blocked'
