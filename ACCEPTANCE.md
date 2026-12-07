## 验收对照

逐项对照 PRD 验收场景：本地通话 PCM frame0 交换后 TS1=6、TS2=3，释放后空闲码 0xD5，由 local_pcm 场景验证通过；三用户同时出局第三通 NO_TRUNK，前两通不受影响，由 trunk_exhaustion 场景验证通过；中继释放后复用，由 trunk_reuse 场景验证通过；重复释放只写一条话单、时长 400ms，由 duplicate_release 场景验证通过；收号超时、无人应答、振铃取消分别返回 DIAL_TIMEOUT、NO_ANSWER、CALLER_CANCEL。20/20 场景全部 passed。

## TDD记录一

预期：resolve("90","1001",{"1001","1002"},[{"prefix":"9","length":4,"group":"OUT"}]) 应返回 {"kind":"INCOMPLETE"}，因为 90 是路由前缀但长度不足 4。实际：实现前调用直接抛 NotImplementedError。失败输出：`pytest student_tests/test_routing_edge.py -q` 显示 FAILED 与 NotImplementedError。通过命令：`pytest grading/test_routing.py student_tests/test_routing_edge.py -q` 全部通过。提交编号：feat(routing) 提交。

## TDD记录二

预期：C1 已占 trunk:T1 时，C2 申请 [user:1002, trunk:T1] 应返回 False，且 pool.owners 不得新增 user:1002。实际：实现前 acquire 抛 NotImplementedError。失败输出：`pytest student_tests/test_partial_acquire.py -q` 显示 FAILED。通过命令：`pytest grading/test_resources.py student_tests/test_partial_acquire.py -q` 全部通过。提交编号：feat(resources) 提交。