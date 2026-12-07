# ACCEPTANCE

## 验收对照

| 验收项 | 预期 | 实际与证据 | 结论 |
| --- | --- | --- | --- |
| 运行二十个场景 | 全部通过 | 20/20，见 [场景结果](results/scenario_results.json) | 通过 |
| PCM 和释放 | 本地输出 6、3，外线输出 128、3，释放输出 0xD5 | 三项换帧检查得到对应值，路由和释放状态见 [事件日志](results/call_events.jsonl) | 通过 |
| 中继耗尽与复用 | 第三通 NO_TRUNK，前两通继续；释放后再次使用 T1 | 占用按逻辑时刻分别为 0→2 与 0→1→0→1，见 [统计](results/metrics.json) 和 [资源图](results/resource_timeline.png) | 通过 |
| 话单与操作台 | 复用场景首条 400 ms，操作台通话推进一秒后记录 1000 ms | [话单](results/cdr.json) 与 HTTP 接口实测相符，被叫真实挂机后清除等待 | 通过 |

## TDD记录一

- 预期。已有同呼叫资源和空闲中继的混合申请遇到其他呼叫占用时，拒绝整批申请，保留原归属。对端释放后整批重试成功。
- 实际失败。测试提交 `7f93fcc` 后执行命令 `python -m pytest student_tests/test_regressions.py -q --tb=short`，在首次申请处得到 `src/resources.py:10: NotImplementedError`。
- 实际通过。资源池以 `fa9e9b5` 提交，加入资源冲突预检。整机实现提交前重跑上述命令，两个测试均通过。本机终端记录为 `.grade/tdd-before.txt` 和 `.grade/tdd-after.txt`。

## TDD记录二

- 预期。应答与振铃超时同为 10004 ms 时，先入队的应答可接通，先入队的超时则结束原呼叫，后续摘机建立新的收号呼叫。
- 实际失败。测试提交 `7f93fcc` 后执行命令 `python -m pytest student_tests/test_regressions.py -q --tb=short`，处理首个摘机事件时得到 `src/project.py:25: NotImplementedError`。
- 实际通过。整机提交 `0dcbe94` 沿用教师的同刻入队顺序，并校验计时器版本与类型。提交前重跑命令得到 `2 passed`，两种入队顺序均满足断言。
