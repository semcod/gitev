import json
import subprocess
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from podman_qualify import qualify
IMAGE='example/python@sha256:'+'a'*64

def test_missing():
    with patch('podman_qualify.probe',return_value={'ready':False}):
        assert qualify(IMAGE)['status']=='blocked'

def test_unpinned():
    with pytest.raises(ValueError): qualify('python:latest')

def test_leading_hyphen_rejected():
    with pytest.raises(ValueError): qualify('-bad/python@sha256:'+'a'*64)

def test_missing_local_image():
    calls=[]
    def fake_run(args, **kwargs):
        calls.append(args)
        if args[:3]==['podman','info','--format']:
            return SimpleNamespace(stdout='true')
        raise subprocess.CalledProcessError(1, args)
    with patch('podman_qualify.probe',return_value={'ready':True}), patch('podman_qualify.subprocess.run',side_effect=fake_run), patch('podman_qualify.execute') as execute:
        r=qualify(IMAGE)
        assert r['status']=='blocked' and r['checks']['local_image'] is False
        assert ['podman','image','inspect','--',IMAGE] in calls
        execute.assert_not_called()

def test_smoke_mock():
    with patch('podman_qualify.probe',return_value={'ready':True}), patch('podman_qualify.subprocess.run',return_value=SimpleNamespace(stdout='true')), patch('podman_qualify.execute',return_value=SimpleNamespace(stdout=json.dumps(dict.fromkeys(['readonly','nonroot','loopback_only','no_caps','no_new_privs'],True)))) as execute:
        r=qualify(IMAGE); assert r['status']=='smoke_pass' and not r['production_ready']; assert '--pull=never' in execute.call_args.args[0]

def test_rootful_blocked():
    with patch('podman_qualify.probe',return_value={'ready':True}), patch('podman_qualify.subprocess.run',return_value=SimpleNamespace(stdout='false')), patch('podman_qualify.execute') as execute:
        assert qualify(IMAGE)['status']=='blocked'; execute.assert_not_called()
