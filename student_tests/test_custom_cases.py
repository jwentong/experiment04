"""自拟测试：资源部分重叠时的原子性、收号总时限、waiting用户不可被叫。"""
from src.resources import ResourcePool
from src.project import Project
from src.scenarios import dial


def test_atomic_partial_overlap_keeps_pool():
	"""两条呼叫共享部分资源时，后一条必须整体失败且不残留任何归属。"""
	p=ResourcePool()
	assert p.acquire('A',['user:1001','trunk:T1'])
	assert not p.acquire('B',['trunk:T2','trunk:T1'])
	assert p.owners=={'user:1001':'A','trunk:T1':'A'}
	assert p.release('B')==0


def test_dial_timeout_is_total_deadline():
	"""数字输入不重置DIAL总时限，超时后业务资源与话路必须清空。"""
	s=Project()
	s.enqueue(0,'OFFHOOK','1001')
	s.enqueue(100,'DIGIT','1001','9')
	s.run(5000)
	c=s.calls['C1']
	assert c.reason=='DIAL_TIMEOUT' and c.state=='ENDED'
	assert not s.pool.owners and not s.tables.pairs and len(s.records)==1


def test_waiting_user_cannot_be_called():
	"""被叫挂机而主叫仍摘机时，主叫进入waiting，真实挂机前不得被再次叫通。"""
	s=Project()
	dial(s,'1001','1002')
	s.enqueue(800,'OFFHOOK','1002')
	s.run(800)
	s.enqueue(1200,'ONHOOK','1002')
	s.run(1200)
	assert '1001' in s.waiting and '1001' not in s.pool.owners
	dial(s,'1003','1001',1300)
	s.run(1800)
	assert s.calls['C2'].reason=='USER_BUSY'
	assert s.records[0]['duration_ms']==400
