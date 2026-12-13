# ACCEPTANCE

## 验收对照

| 验收项 | 预期 | 实际结果 | 证据路径 | 结论 |
|---|---|---|---|---|
| 20 个确定性场景 | 全部 passed | 20/20 | results/scenario_results.json | 通过 |
| 本地 PCM | 输出帧 1 的 TS1=6、TS2=3 | 与预期一致 | results/call_events.jsonl（local_pcm） | 通过 |
| 外线 PCM | 输出链路 0 的 TS1=128、链路 1 的 TS9=3 | 与预期一致 | results/call_events.jsonl（trunk_pcm） | 通过 |
| 释放 | 话路清空、输出回到 0xD5 | pairs 为空、输出为 0xD5 | results/call_events.jsonl（local_release） | 通过 |
| 中继耗尽 | attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、原因 NO_TRUNK | 数值与预期完全一致 | results/metrics.json | 通过 |
| 中继复用 | 占用曲线 0、1、0、1；首条话单 400 ms | 与预期一致 | results/resource_timeline.png、results/cdr.json | 通过 |
| 自拟测试 | 至少 2 项且可运行 | 4 项全部通过 | student_tests/test_my_case.py | 通过 |
| 全量测试 | grading + student_tests 全绿 | 45 passed | 命令输出见 AI_LOG.md | 通过 |

## TDD记录一

**目标行为**：路由表中出现相同前缀与相同长度时，`resolve` 必须抛 ValueError，避免最长前缀匹配出现歧义。
**预期**：传入 `[{'prefix':'9','length':4,'group':'OUT'},{'prefix':'9','length':4,'group':'OUT2'}]` 并解析 `9001` 时抛出 ValueError。
**失败**：先写 `test_duplicate_route_config_is_rejected`，执行 `python -m pytest student_tests -q`，实际报 `DID NOT RAISE <class 'ValueError'>`，说明原实现会静默取第一条路由。
**修复**：在 `resolve` 开头用 `(prefix, length)` 集合去重，重复即抛异常。
**通过**：再次执行同一命令，该用例通过（4 passed）。
**命令**：`python -m pytest student_tests -q`
**提交**：本次修复随 PR 提交，commit 编号见 PR 页面的最新提交。

## TDD记录二

**目标行为**：ANSWER 与 HANGUP 只对外线呼叫生效，本地呼叫收到外线 HANGUP 必须保持原状态。
**预期**：1001 与 1002 接通后注入 `HANGUP(call_id='C1')`，C1 仍为 CONNECTED、pairs 仍为 1、records 为空。
**失败**：先写 `test_hangup_only_applies_to_trunk_calls`，执行 `python -m pytest student_tests -q`，实际报 `assert 'ENDED' == 'CONNECTED'`，本地通话被误拆并写了话单。
**修复**：在 `Project._external` 的 HANGUP 分支先判断 `call.trunk` 是否为空，为空立即返回。
**通过**：重跑 `python -m pytest student_tests -q` 为 4 passed，`python -m pytest grading student_tests -q` 为 45 passed。
**命令**：`python -m pytest grading student_tests -q`
**提交**：与上一项合并提交，commit 编号见 PR 页面的最新提交；失败与通过日志保存在 `exp04/tdd_fail.log`、`exp04/tdd_pass.log`。
