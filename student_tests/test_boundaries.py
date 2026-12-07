import pytest
from src.resources import ResourcePool
from src.routing import resolve


def test_atomic_conflict_preserves_all_owners():
    pool = ResourcePool()
    pool.acquire('C1', ['trunk:T1'])
    before = dict(pool.owners)
    assert not pool.acquire('C2', ['user:1002', 'trunk:T1'])
    assert pool.owners == before
    assert pool.release('C2') == 0
    assert pool.owners == before


def test_local_priority_and_longest_prefix_with_custom_numbers():
    users = ['21', '91']
    routes = [dict(prefix='9', length=2, group='A'),
              dict(prefix='98', length=3, group='B'),
              dict(prefix='9', length=3, group='OUT')]
    assert resolve('91', '21', users, routes) == dict(kind='LOCAL', target='91')
    assert resolve('981', '21', users, routes) == dict(kind='TRUNK', target='981', group='B')
    assert resolve('９', '21', users, routes) == dict(kind='INVALID')


def test_two_callers_compete_for_same_callee():
    from src.project import Project
    from src.scenarios import dial
    s = Project()
    dial(s, '1001', '1002')
    dial(s, '1003', '1002')
    s.enqueue(800, 'OFFHOOK', '1002')
    s.run(800)
    assert s.calls['C1'].state == 'CONNECTED'
    assert s.calls['C2'].reason == 'USER_BUSY'
    assert s.pool.owners['user:1002'] == 'C1'
    assert len(s.tables.pairs) == 1


def test_late_digits_do_not_extend_dial_deadline():
    from src.project import Project
    s = Project()
    s.enqueue(0, 'OFFHOOK', '1001')
    s.enqueue(4999, 'DIGIT', '1001', '1')
    s.run(5000)
    assert s.calls['C1'].reason == 'DIAL_TIMEOUT'
    assert not s.pool.owners


def test_timeout_same_token_wrong_kind_is_ignored():
    from src.project import Project
    from src.scenarios import dial
    s = Project()
    dial(s, '1001', '1002')
    s.run(400)
    c = s.calls['C1']
    before = s.snapshot()
    s.enqueue(400, 'TIMEOUT', value='DIAL', call_id=c.call_id, token=c.token)
    s.run(400)
    assert s.snapshot() == before


@pytest.mark.parametrize('answer_first', [True, False])
def test_same_millisecond_respects_enqueue_order(answer_first):
    from src.project import Project
    from src.scenarios import dial
    s = Project()
    dial(s, '1001', '9001')
    kinds = ['ANSWER', 'HANGUP'] if answer_first else ['HANGUP', 'ANSWER']
    for kind in kinds:
        s.enqueue(800, kind, call_id='C1')
    s.run(800)
    assert len(s.records) == 1
    assert s.records[0]['answer_ms'] == (800 if answer_first else None)
    assert s.records[0]['reason'] == ('NORMAL_CLEAR' if answer_first else 'CALLER_CANCEL')
    assert not s.pool.owners and not s.tables.pairs


def test_trunk_exhaustion_preserves_connected_calls_and_pcm():
    from src.scenarios import scenario
    from src.switch_engine import sample_frame, exchange_frame, run_frames
    s, ok = scenario('trunk_exhaustion')
    assert ok
    frame = sample_frame()
    out = exchange_frame(frame, s.tables)
    assert out[0, 1] == frame[1, 9] and out[1, 9] == frame[0, 1]
    assert out[0, 2] == frame[1, 10] and out[1, 10] == frame[0, 2]
    assert run_frames([frame], s.tables)[0]['available_frame_id'] == 1
    s.enqueue(1200, 'HANGUP', call_id='C1')
    s.run(1200)
    out = exchange_frame(frame, s.tables)
    assert int(out[0, 1]) == int(out[1, 9]) == 0xD5
    assert out[0, 2] == frame[1, 10]
