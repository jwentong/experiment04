from src.routing import resolve
from src.config import USERS,ROUTES

def test_local():
    assert resolve('1008','1001',USERS,ROUTES)=={'kind':'LOCAL','target':'1008'}
def test_prefix():
    assert all(resolve(d,'1001',USERS,ROUTES)['kind']=='INCOMPLETE' for d in ['', '1','10','100','9','90','900'])
def test_invalid():
    assert all(resolve(d,'1001',USERS,ROUTES)['kind']=='INVALID' for d in ['7','1009','90011','9x01','１００２'])
def test_self():
    assert resolve('1001','1001',USERS,ROUTES)['kind']=='SELF_CALL'
def test_longest():
    routes=ROUTES+[{'prefix':'90','length':4,'group':'SPECIAL'}]
    assert resolve('9001','1001',USERS,routes)['group']=='SPECIAL'
def test_configured():
    assert resolve('2002','2001',['2001','2002'],[])['kind']=='LOCAL'
