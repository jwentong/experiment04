"""补充事件顺序、状态隔离、总收号时限与双向PCM释放反例。"""
import pytest
from src.project import Project
from src.scenarios import connected, dial
from src.switch_engine import exchange_frame, run_frames, sample_frame
from src.switch_models import IDLE


def test_busy_failure_does_not_mark_another_calls_peer_waiting():
    switch = connected()
    before = (dict(switch.pool.owners), set(switch.waiting), dict(switch.hooks))
    dial(switch, '1003', '1002', 900)
    switch.run(1300)
    assert switch.calls['C2'].reason == 'USER_BUSY'
    assert switch.pool.owners == before[0]
    assert switch.waiting == before[1] | {'1003'}
    assert switch.hooks['1002'] == before[2]['1002'] == 1


@pytest.mark.parametrize('answer_first', [True, False])
def test_same_millisecond_answer_and_cancel_follow_enqueue_order(answer_first):
    switch = Project()
    dial(switch, '1001', '9001')
    events = [('ANSWER', None), ('ONHOOK', '1001')]
    if not answer_first:
        events.reverse()
    for kind, user in events:
        switch.enqueue(800, kind, user, call_id='C1')
    switch.run(800)
    record, = switch.records
    assert record['reason'] == ('NORMAL_CLEAR' if answer_first else 'CALLER_CANCEL')
    assert record['answer_ms'] == (800 if answer_first else None)
    assert record['duration_ms'] == 0
    assert not switch.pool.owners and not switch.tables.pairs


def test_digits_do_not_extend_total_collection_timeout():
    switch = Project()
    switch.enqueue(0, 'OFFHOOK', '1001')
    switch.enqueue(4900, 'DIGIT', '1001', '1')
    switch.run(5000)
    assert switch.calls['C1'].reason == 'DIAL_TIMEOUT'
    assert switch.records[0]['end_ms'] == 5000


def test_wrong_timeout_type_and_local_external_events_are_ignored():
    switch = Project()
    dial(switch, '1001', '1002')
    switch.run(400)
    call = switch.calls['C1']
    before = switch.snapshot()
    switch.enqueue(400, 'TIMEOUT', value='DIAL', call_id='C1', token=call.token)
    switch.enqueue(400, 'ANSWER', call_id='C1')
    switch.enqueue(400, 'HANGUP', call_id='C1')
    switch.enqueue(400, 'DIGIT', '1002', '7')
    switch.enqueue(400, 'ONHOOK', '1002')
    switch.run(400)
    assert switch.snapshot() == before


def test_waiting_peer_must_really_hang_up_before_reuse():
    switch = connected()
    switch.enqueue(900, 'ONHOOK', '1001')
    switch.enqueue(901, 'OFFHOOK', '1002')
    dial(switch, '1003', '1002', 1000)
    switch.run(1400)
    assert len(switch.calls) == 2 and switch.calls['C2'].reason == 'USER_BUSY'
    assert switch.hooks['1002'] == 1 and '1002' in switch.waiting
    switch.enqueue(1500, 'ONHOOK', '1002')
    switch.enqueue(1501, 'OFFHOOK', '1002')
    switch.run(1501)
    assert switch.calls['C3'].caller == '1002'
    assert switch.calls['C3'].state == 'COLLECTING'


@pytest.mark.parametrize('external', [False, True])
def test_pcm_bytes_frame_delay_and_idle_after_release(external):
    switch = connected(external)
    frame = sample_frame()
    result, = run_frames([frame], switch.tables)
    assert result['input_frame_id'] == 0 and result['available_frame_id'] == 1
    peer = (1, 9) if external else (0, 2)
    assert int(result['output'][0, 1]) == (128 if external else 6)
    assert int(result['output'][peer]) == 3
    switch.enqueue(1200, 'ONHOOK', '1001')
    switch.run(1200)
    output = exchange_frame(frame, switch.tables)
    assert int(output[0, 1]) == int(output[peer]) == IDLE == 0xD5
    assert not switch.tables.s_map and not any(switch.tables.t_maps)
