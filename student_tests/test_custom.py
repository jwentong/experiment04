from src.project import Project
from src.scenarios import dial
from src.resources import ResourcePool


def test_resource_collision_after_partial_assignment_keeps_original_owner():
    pool = ResourcePool()
    assert pool.acquire('C1', ['user:1001', 'trunk:T1'])
    assert not pool.acquire('C2', ['user:1002', 'trunk:T1'])
    assert pool.owners == {'user:1001': 'C1', 'trunk:T1': 'C1'}


def test_trunk_reuse_after_external_hangup():
    project = Project()
    dial(project, '1001', '9001')
    project.enqueue(800, 'ANSWER', call_id='C1')
    project.run(800)

    project.enqueue(1200, 'HANGUP', call_id='C1')
    project.run(1200)

    dial(project, '1003', '9003', 1300)
    project.run(1700)
    assert project.calls['C2'].trunk == 'T1'
    assert project.pool.owners['trunk:T1'] == 'C2'
