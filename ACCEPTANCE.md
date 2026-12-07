# ACCEPTANCE

## 验收对照

预期：20 个固定场景全部通过，生成 scenario_results.json、call_events.jsonl、cdr.json、metrics.json 和 resource_timeline.png；本地与外线 PCM 字节正确，释放后资源和 T/S 表项清空。实际：运行 python -m src.run_experiment 输出 20/20 scenarios passed，5 个结果文件均生成；scenario_results.json 为 passed=20、total=20；metrics.json 与 trunk_exhaustion 统计一致。失败：分项实现前曾出现 NotImplementedError，属于初始待完成状态；实现后公开测试和场景均通过。命令：python -m pytest grading student_tests -q。提交：本地 Git 提交（实验四完成版）。

## TDD记录一

预期：ResourcePool 在 A 已占用 user:1001 和 trunk:T1 时，B 申请 user:1002 与 trunk:T1 应返回 False，owners 完全不变；A 重复申请同一组资源应成功且不重复写入。实际：student_tests/test_my_case.py::test_resource_acquire_is_atomic_and_idempotent 通过，失败场景下 owners 保持原样，重复申请后 owners 仍为两条。失败：如果先写入 user:1002 再发现 trunk:T1 冲突，就会留下部分占用；实现采用先检查全部 keys 再一次写入，避免该失败。通过：断言全部通过。命令：python -m pytest student_tests -q。提交：本地 Git 提交（实验四完成版）。

## TDD记录二

预期：trunk_exhaustion 场景中 C1、C2 已接通并分别占用 T1、T2，第三通 C3 因无可用中继结束为 NO_TRUNK；C1、C2 状态仍为 CONNECTED，T1/T2 归属不变，统计 attempts=3、answered=2、active=2、trunks_used=2、reasons={'NO_TRUNK':1}。实际：scenario('trunk_exhaustion') 返回 True，C1、C2 为 CONNECTED，C3.reason=NO_TRUNK，metrics.json 与预期一致。失败：如果中继耗尽时错误调用 finish 释放已有呼叫，C1/C2 会被误清理；实现只释放当前调用自己的资源。通过：自拟测试和 Project 场景测试均通过。命令：python -m pytest grading/test_project.py student_tests -q。提交：本地 Git 提交（实验四完成版）。
