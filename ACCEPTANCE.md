# ACCEPTANCE

## 验收对照

验收条件、预期、实际和证据逐项对照如下。路由预期为完整本地号码优先、最长前缀出局、非法输入结束；实际通过 6 项路由测试。资源预期为跨呼叫冲突时整体失败、相同呼叫重复申请成功、释放只删除本呼叫资源；实际通过 6 项资源测试。话单预期为仅接受 `ENDED` 呼叫、应答时长从 `answer_ms` 起算、零尝试接通率为 0；实际通过 6 项统计测试。整机预期为 20 个场景全部通过，实际输出 `20/20 scenarios passed`。

结果文件方面，`scenario_results.json` 的 passed/total 为 20/20；`metrics.json` 为 attempts 3、answered 2、completed 1、active 2、trunks_used 2；`call_events.jsonl` 共 150 行；`cdr.json` 含 15 张实际结束话单；`resource_timeline.png` 同时包含中继耗尽和 T1 释放复用曲线。验收命令包括 `python -m src.run_experiment` 和 `python -m pytest grading student_tests -q`。提交字段：本地实现提交为 `419d5cc`（完成实验四整机联调与本地验收）；仓库远程为 `https://github.com/15890693622/experiment04.git`，分支 `main`，外部 PR 尚未创建。

## TDD记录一

功能选择为“多个资源申请必须原子完成”。预期是在 C1 已占用 `user:1002` 时，C2 申请 `user:1001` 与 `user:1002` 应返回 `False`，归属表仍只含 C1 的旧资源；重复资源键应抛出 `ValueError` 且不写入任何键。原始桩实现只抛出 `NotImplementedError`，该验收测试无法通过；这构成初始失败状态。实现改为先列出并校验所有键，检查其他呼叫占用，全部通过后再统一写入。修复后 `grading/test_resources.py` 的 6 项测试通过，使用命令 `python -m pytest grading/test_resources.py -q`；本地替代运行器同样 6 项通过。提交字段：实现提交 `419d5cc`。

该记录关注的不只是返回布尔值，还检查失败后的 `owners` 内容，因此可以发现“先占用第一个再发现第二个忙”的隐蔽错误。相同呼叫再次申请会成功，而不同呼叫不能覆盖已有归属。释放测试进一步确认只删除本 `call_id` 的键并返回数量，重复释放返回 0，不会影响另一通呼叫。通过证据位于 `results/call_events.jsonl` 的资源快照和资源测试输出。

## TDD记录二

功能选择为“中继耗尽不得破坏已有呼叫，释放后应复用 T1”。预期是 1001、1002、1003 同时拨出局号码，前两通分别占用 T1、T2，第三通以 `NO_TRUNK` 结束；800 ms 两通应答后仍有 2 条中继占用和 2 组双向话路。1200 ms 释放 C1 后，T1 及其话路应消失；1004 在 1300 ms 发起的新呼叫到 1700 ms 应重新选择 T1，并在 2100 ms 应答。失败表现可包括第三通占用时覆盖旧归属、中继耗尽错误清理活动呼叫、释放不删除中继或新呼叫不选择已释放的 T1。

自拟测试 `student_tests/test_my_case.py::test_third_trunk_call_does_not_disturb_active_calls_and_release_reuses_t1` 对上述过程逐步断言。实际运行中，首次完整实现暴露了本地被叫 `OFFHOOK` 误创建呼叫的问题，修复该应答分支后 20 个场景全部通过，自拟中继测试也通过。命令为 `python -m pytest student_tests -q`，本地兼容运行器实际执行两个自拟测试得到 2 项通过、0 项失败。提交字段：实现提交 `419d5cc`；外部 PR 未创建。
