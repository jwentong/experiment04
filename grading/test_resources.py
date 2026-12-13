import pytest
from src.resources import ResourcePool

def test_acquire():
    p=ResourcePool();assert p.acquire('A',['u1','u2']);assert p.owners=={'u1':'A','u2':'A'}
def test_atomic():
    p=ResourcePool();p.acquire('A',['u2']);assert not p.acquire('B',['u1','u2']);assert p.owners=={'u2':'A'}
def test_idempotent_acquire():
    p=ResourcePool();p.acquire('A',['u1']);assert p.acquire('A',['u1']);assert len(p.owners)==1
def test_release_owner_only():
    p=ResourcePool();p.acquire('A',['u1']);p.acquire('B',['u2']);assert p.release('A')==1;assert p.owners=={'u2':'B'}
def test_release_twice():
    p=ResourcePool();p.acquire('A',['u1']);assert p.release('A')==1;assert p.release('A')==0
def test_duplicate_keys():
    p=ResourcePool()
    with pytest.raises(ValueError):p.acquire('A',['u1','u1'])
    assert not p.owners
