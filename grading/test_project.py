from src.scenarios import scenario

def test_local_pcm():
    assert scenario('local_pcm')[1]

def test_local_release():
    assert scenario('local_release')[1]

def test_peer_release():
    assert scenario('peer_release')[1]

def test_duplicate_release():
    assert scenario('duplicate_release')[1]

def test_wait_onhook():
    assert scenario('wait_onhook')[1]

def test_stale_timer():
    assert scenario('stale_timer')[1]

def test_concurrent_local():
    assert scenario('concurrent_local')[1]

def test_busy_preserves():
    assert scenario('busy_preserves')[1]

def test_trunk_pcm():
    assert scenario('trunk_pcm')[1]

def test_trunk_release():
    assert scenario('trunk_release')[1]

def test_trunk_reuse():
    assert scenario('trunk_reuse')[1]

def test_trunk_exhaustion():
    assert scenario('trunk_exhaustion')[1]

def test_invalid():
    assert scenario('invalid')[1]

def test_self_call():
    assert scenario('self_call')[1]

def test_dial_timeout():
    assert scenario('dial_timeout')[1]

def test_no_answer():
    assert scenario('no_answer')[1]

def test_cancel_ringing():
    assert scenario('cancel_ringing')[1]

def test_network_failure():
    assert scenario('network_failure')[1]

def test_duplicate_sample():
    assert scenario('duplicate_sample')[1]

def test_no_route():
    assert scenario('no_route')[1]
