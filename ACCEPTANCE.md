# ACCEPTANCE

## 验收对照
预期：routing/resources/records/project 四模块实现后，`python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q` 通过 18 项，`python -m pytest grading/test_project.py -q` 通过 20 个场景，`python -m src.run_experiment` 输出 20/20 并生成五个结果文件，`python -m pytest grading student_tests -q` 全部通过。实际：18 passed、20 passed、20/20 scenarios passed、43 passed，与预期一致。证据路径：results/scenario_results.json（20 项 passed）、results/call_events.jsonl（逐事件日志）、results/cdr.json（15 条结束话单）、results/metrics.json（attempts=3、answered=2、completed=1、active=2、answer_rate≈0.6667、trunks_used=2、reasons={NO_TRUNK:1}）、results/resource_timeline.png（中继阶梯图）；并核对 examples/teacher_results 下的三个 JSON 与本人生成结果逐字段一致。结论：全部通过，未发现偏离 PRD 的项。

## TDD记录一
目标：验证 ResourcePool.acquire 的原子性，防止“申请多个资源时任一键冲突却留下部分占用”。预期：A 占用 u2 后，B 申请 [u1, u2] 返回 False，且 u1 不被写入，owners 保持 {'u2':'A'}。实际：先用存根实现运行，得到 `NotImplementedError` 于 src/resources.py、`1 failed`；实现后重跑得到 `1 passed`，断言成立。失败：`python -m pytest student_tests/test_my_cases.py::test_acquire_failure_leaves_no_partial_ownership -q` 输出 FAILED（存根阶段）。通过：同一命令在实现后输出 1 passed。命令：见上。提交：完成实验四整机联调与验收。

## TDD记录二
目标：验证中继耗尽时第三通呼叫整通结束且不破坏已接通的两通，防止“释放过度”或“误释他人中继”。预期：1001→9001 占 T1、1002→9002 占 T2 并应答后，1003→9003 得到 NO_TRUNK；C1/C2 仍 CONNECTED、pairs 为 2、资源归属恰为 4 项、话单恰 1 条（NO_TRUNK）。实际：先用存根实现运行，得到 `NotImplementedError` 于 src/project.py、`1 failed`；实现后重跑得到 `1 passed`，断言成立。失败：`python -m pytest student_tests/test_my_cases.py::test_trunk_exhaustion_preserves_existing_calls -q` 输出 FAILED（存根阶段）。通过：同一命令在实现后输出 1 passed。命令：见上。提交：完成实验四整机联调与验收。
