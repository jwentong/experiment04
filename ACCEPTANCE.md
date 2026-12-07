# ACCEPTANCE

## 验收对照
预期：20 个场景全部通过并生成 5 个结果文件。实际：运行 `python -m src.run_experiment` 输出 20/20，results 下生成 scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png。证据：results/scenario_results.json 中 passed=20、total=20；命令：`python -m src.run_experiment`；提交：见本 PR 分支。

## TDD记录一
预期：ResourcePool 申请 [空闲 u1, 已占用 u2] 应整体失败、不留下 u1。失败：先写后查的实现会返回 True 并留下 u1。通过：改为“先检查全部键、再一次性写入”后返回 False 且 owners 不变。命令：`python -m pytest student_tests -q`；提交：见本 PR 分支。

## TDD记录二
预期：第三通出局呼叫在 T1、T2 都占用时应得到 NO_TRUNK，且前两通已接通呼叫不被破坏。失败：若复用或覆盖中继资源，前两通会被拆掉。通过：中继选择只在空闲时 acquire，失败即 NO_TRUNK。命令：`python -m pytest student_tests -q`；提交：见本 PR 分支。
