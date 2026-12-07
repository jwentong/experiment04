# ACCEPTANCE

## 验收对照

`results/` 中的五项产物随提交交付。`.grade/` 中的原始终端输出和截图保存在本地实验工程，以下记录列出可重跑的命令、实际结论和证据位置。

| 验收项 | 预期 | 实际与结论 | 证据 |
| --- | --- | --- | --- |
| 场景和话单 | 20/20，事件、话单和统计能随运行器逐项重现 | 20/20；150 条事件快照、场景结果、话单和统计的解析结果与教师示例一致，通过 | `results/scenario_results.json`、`results/call_events.jsonl`、`results/cdr.json`、`results/metrics.json` |
| PCM 与释放 | 本地 6/3、外线 128/3，帧 0 的输出在帧 1 可用，释放后为 0xD5 | 从 Project 实际 T/S 表交换帧并核对各字节，通过 | `.grade/artifact-check.log` |
| 中继耗尽与复用 | 第三通 NO_TRUNK，统计 3 次尝试、2 次应答、2 条占用；释放后复用 T1 | 接通率 2/3，已结束时长总计 0 ms；复用占用依次为 0、1、0、1，首条话单 400 ms，通过 | `results/metrics.json`、`results/cdr.json`、`results/resource_timeline.png` |
| 教师操作台 | 本地摘机应答、推进 1 秒、挂机生成 1000 ms 话单；外线应答、耗尽、释放复用 | Chrome 实测通过，等待挂机的被叫实际挂机后恢复，第三通返回 NO_TRUNK，释放 T1 后下一通占用 T1，T2 上的通话保留 | `.grade/browser-check.log`、`.grade/local-console.png`、`.grade/trunk-console.png` |

## TDD记录一

**预期** C1 一批申请中己方资源、空闲 T1、C2 的用户资源同时出现时，整批失败并保持原归属。C2 还能申请 T1，释放 C1 不影响 C2。**初次实际** 测试在首次 `ResourcePool.acquire` 即触发 `NotImplementedError: 请完成实验四任务`，结果为 `1 failed`。**修复后实际** 原命令重跑为 `1 passed`，覆盖完整归属断言。

- 命令 `python -m pytest student_tests/test_switchboard_cases.py::test_failed_batch_preserves_both_owners_and_leaves_trunk_available -q --tb=short`
- 失败证据 `.grade/tdd-resource-before.log`，通过证据 `.grade/tdd-resource-after.log`。
- 提交字段  教师基线 `896d749`。失败与通过测试执行时的改动均在本地工作树，整机提交版本由课程 PR 的提交记录定位。

## TDD记录二

**预期** 外线应答与振铃超时同在 10400 ms。应答先入队则接通且无结束话单，超时先入队则结束为 NO_ANSWER、释放全部资源并只写一条时长为 0 的话单。**初次实际** 两种顺序都在初次摘机处理处触发 `Project.handle` 的 `NotImplementedError: 请完成实验四任务`，结果为 `2 failed`。**修复后实际** 原命令重跑为 `2 passed`，两种顺序均满足预期。

- 命令 `python -m pytest student_tests/test_switchboard_cases.py::test_external_answer_and_ring_timeout_at_same_millisecond -q --tb=short`
- 失败证据 `.grade/tdd-timing-before.log`，通过证据 `.grade/tdd-timing-after.log`。
- 提交字段  教师基线 `896d749`。失败与通过测试执行时的改动均在本地工作树，整机提交版本由课程 PR 的提交记录定位。
