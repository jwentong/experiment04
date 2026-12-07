# ACCEPTANCE

## 验收对照

逐项对照 SPEC.md 的验收标准，写明预期、实际、证据路径与结论。第一项路由与资源：预期 `pytest grading/test_routing.py grading/test_resources.py` 全过，实际为全部通过，证据 grading/test_routing.py 与 grading/test_resources.py 的 pytest 输出。第二项话单：预期应答时长、未应答为零、0ms 应答有效、非 ENDED 抛错、零尝试分母为 0，实际 `grading/test_records.py` 6 passed。第三项接续：预期 20 场景全过，实际 `pytest grading/test_project.py` 20 通过。第四项结果文件：预期 `python -m src.run_experiment` 输出 20/20 并生成 5 文件，实际输出 “20/20 scenarios passed”，results/ 下 scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png 均存在，且 `grading/test_integration.py` 5 passed。第五项与教师参考一致性：预期三个 JSON 相等、逐事件日志一致，实际 `scenario_results.json`、`cdr.json`、`metrics.json` 与 examples/teacher_results 相等，call_events.jsonl 修正后 150 行差异为 0。第六项操作台：预期 CONNECTED、duration_ms=1000、对端继续 waiting，实际经 /api/event 验证全部符合。结论：SPEC 验收标准全部达成。

## TDD记录一

本记录锁定资源原子性：某呼叫一次申请多个资源时，只要一个被他人占用，整体必须失败且不留半占用。预期：`ResourcePool().acquire('A',['user:1001','trunk:T1'])` 成功后，`acquire('B',['user:1002','trunk:T1'])` 返回 False，owners 仍只有 A 的两个键。失败：实现前运行 `python -m pytest student_tests -q -p no:cacheprovider`，test_partial_acquire_leaves_no_residue 失败，堆栈为 `src/resources.py:10: NotImplementedError`（3 failed in 0.17s）。通过：实现“先全检查、后一次性写入”后重跑同一命令，该用例通过，最终 3 passed。命令：`python -m pytest student_tests/test_competition.py::test_partial_acquire_leaves_no_residue -q`。提交：证据来自工作区运行，对应源码文件 src/resources.py（基线提交 896d749，变更尚未 git 提交）。

## TDD记录二

本记录锁定“中继耗尽不得破坏已接通呼叫”：三条出局呼叫只有 T1、T2 两中继，第三条必须 NO_TRUNK，前两条 CONNECTED 的话路与资源保持不变。预期：C3.reason==NO_TRUNK、C1/C2 仍 CONNECTED、pairs 长度 2、owners 恰为四个业务键；释放一通后新呼叫重占 T1。失败：实现前同命令中 test_trunk_exhaustion_preserves_connected_calls 失败于 `src/project.py:25: NotImplementedError`。实现过程中还出现一次语义失败：首次实现把路由组名当 kind 返回，C3.reason 实际为 INVALID（断言期望 NO_TRUNK），修正为 kind=TRUNK 并携带 group 后通过。通过：最终运行 `python -m pytest student_tests grading/test_project.py -q -p no:cacheprovider` 全过，trunk_exhaustion 场景与自拟测试均通过，释放后 C4 重占 T1 且 C2 保持 CONNECTED。命令：`python -m pytest student_tests/test_competition.py::test_trunk_exhaustion_preserves_connected_calls -q`。提交：证据对应 src/project.py 与 src/routing.py（基线提交 896d749，变更尚未 git 提交）。
