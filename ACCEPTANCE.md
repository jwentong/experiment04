# ACCEPTANCE

## 验收对照
对照 PRD 验收项逐条检查：routing 实现完整本地号码优先、最长前缀路由、INCOMPLETE 与 INVALID 判定，且未写死 1001 或 9001；resources 实现原子 acquire、重复键 ValueError、同呼叫重复申请成功、release 返回删除数量且重复释放返回 0；records 实现 make_record 仅接受 ENDED、未应答 answer_ms 为空且 duration_ms 为 0、summarize 统计字段齐全且零尝试接通率为 0；project 实现收号、路由、资源申请、振铃、接通、挂机、超时、中继耗尽与复用，finish 幂等且不强行改对端 hooks。实际运行 src.run_experiment 得到 20/20，五个结果文件已生成；本地 PCM、中继 PCM、中继耗尽、中继复用统计均与规范一致。结论为代码验收项通过。

## TDD记录一
针对资源原子申请先写测试：占用 user:1001 后，让另一呼叫申请 user:1002 与 user:1001，预期返回 False 且 user:1002 不进入 owners；重复键预期抛 ValueError；release 预期只删本呼叫资源。预期结果为部分失败不遗留占用。实际在未完成实现前运行 pytest 时，acquire 抛出 NotImplementedError，测试失败，证明测试能发现缺失实现。完成 ResourcePool 后重新运行 `.\.venv\Scripts\python.exe -m pytest student_tests/test_custom_competition.py -q`，该测试通过。提交字段：本地实现并验证后随实验四整机提交。

## TDD记录二
针对中继耗尽不破坏已有呼叫先写场景测试：1001、1002、1003 分别拨 9001、9002、9003，前两通在 800ms 应答，预期第三通以 NO_TRUNK 结束，前两通保持 CONNECTED，pairs 为 2，owners 为 4；1200ms 释放第一通后，1004 拨 9004 应复用 T1 并接通。预期结果为全忙拒绝且释放后可复用。实际在 project 未实现前运行测试抛出 NotImplementedError，测试失败；完成 project 与 records 后重新运行同一 pytest 命令，该测试通过，并配合 `python -m src.run_experiment` 确认 trunk_exhaustion 与 trunk_reuse 场景通过。提交字段：本地整机联调完成后提交。
