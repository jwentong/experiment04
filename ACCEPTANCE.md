# ACCEPTANCE

## 验收对照

| 验收项 | 预期 | 实际 | 证据路径 | 结论 |
|---|---|---|---|---|
| 整机场景 | 20 个场景全部通过 | 20/20，逐项 passed 为 true | `results/scenario_results.json` | 通过 |
| 路由 | 五种返回判定正确，最长前缀生效 | 6 项用例通过 | `grading/test_routing.py` | 通过 |
| 资源 | 原子申请、幂等、按呼叫释放 | 6 项用例通过 | `grading/test_resources.py` | 通过 |
| 话单与统计 | 仅 ENDED 出话单，八项统计口径正确 | 6 项用例通过 | `grading/test_records.py` | 通过 |
| 结果文件 | 五个文件与重跑结果一致 | 5 项集成用例通过 | `results/`、`grading/test_integration.py` | 通过 |
| 自拟测试 | 至少 2 项且可独立运行 | 3 项，一次运行全部通过 | `student_tests/test_my_cases.py` | 通过 |
| 手算核对 | PCM 3/6 对调、128/3 双向、释放后 213 | 19 项全部符合 | `evidence/02-handcalc.txt` | 通过 |
| 中继耗尽 | attempts=3、answered=2、active=2、trunks_used=2 | 与预期逐项一致 | `results/metrics.json` | 通过 |
| 操作台 | 完整呼叫推进 1000ms 后话单 1000ms | duration_ms=1000 | `evidence/03-console.txt` | 通过 |
| 云端评分 | 实验部分满分 | 70/70，提交 7344be1 | PR #12 机器人评论 | 通过 |

验收命令统一为 `pytest grading student_tests -q`，最终输出 `47 passed`；唯一未通过的是本文件与其余四份文档当时尚未提交，补交后 report 组六项用例应全部通过。

## TDD记录一

功能是 `ResourcePool.acquire` 的原子申请。预期是：当 `u2` 已被呼叫 A 持有时，呼叫 B 申请 `['u1','u2']` 必须失败，并且 `owners` 保持为 `{'u2':'A'}`，不能出现 `u1` 被 B 占住的中间状态。测试命令是 `pytest grading/test_resources.py -q`。首次运行失败：实现尚未编写，6 项用例全部抛 `NotImplementedError`，失败日志保存在 `evidence/01-baseline-fail.txt`，其中 `test_atomic` 明确断言失败后 `owners` 仍只有 `u2`。实现修改是把原来的"逐个键检查并写入"改成"先遍历全部键确认可用，再统一写入"。修改后重新执行同一命令，输出 `6 passed`，其中 `test_atomic`、`test_idempotent_acquire`、`test_release_twice`、`test_duplicate_keys` 均通过。该改动随提交 `7344be1` 进入 PR。

## TDD记录二

功能是出局选路与 NO_TRUNK 清理，即"中继全忙时不得破坏已接通呼叫"。预期是三通出局呼叫中，前两通分别占用 T1、T2 并接通，第三通结束为 NO_TRUNK，同时 `user:1003` 不得残留在 owners 中，owners 恰好 4 项、已接通的 pairs 仍为 2。测试命令是 `pytest student_tests -q`，用例为 `test_no_trunk_leaves_no_residue`。首次运行失败：用例只推进到振铃阶段就断言 `pairs` 为 2，实际为 0，原因是振铃阶段本来就不建立话路，属于断言条件不完整，而不是整机逻辑错误。修改是在测试中先补 `ANSWER C1`、`ANSWER C2` 两个事件再断言，并增加"两通仍为 CONNECTED"的检查。修改后重新执行，输出 `3 passed`。随后用 `pytest grading/test_project.py -q` 复核 `test_trunk_exhaustion` 也通过，说明实现本身没有被测试改动带偏。该用例与实现一并通过提交 `7344be1` 推送。
