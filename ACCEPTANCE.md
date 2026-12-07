# ACCEPTANCE

姓名：卢学翔　学号：2024280318

## 验收对照

逐项对照验收标准（预期→实际→证据→结论）。号码路由：预期 1009、90011、9x01、全角１００２ 判 INVALID，9/90/900 判 INCOMPLETE，9001 在附加 90 前缀路由时取 SPECIAL 组；实际全部符合，证据为 pytest grading/test_routing.py -q 输出 6 passed，结论通过。资源池：预期部分申请失败后 owners 与申请前完全一致、重复申请成功、重复释放返回 0、重复键抛 ValueError；实际为 6 passed，证据 grading/test_resources.py，结论通过。话单统计：预期未应答 duration_ms=0、0ms 应答有效、零尝试 answer_rate=0、接通率分母为全部尝试；实际 6 passed，证据 grading/test_records.py，结论通过。整机：预期 20 场景全 passed，实际 pytest grading/test_project.py -q 为 20 passed，结论通过。结果文件：预期四个 JSON 与 examples/teacher_results 逐字段一致、PNG 不小于 800×400，实际 cdr.json／metrics.json／scenario_results.json／call_events.jsonl 完全一致、图为 1200×900，证据 results/ 与 examples/，结论通过；中途唯一偏差是 call_events 有 19 行 calls[].callee 不同，已修正并复测一致。操作台手测：预期 1001→1002 接通后推进 1s 挂机得到 duration_ms=1000 且 1002 仍需挂机，实际 records.duration_ms=1000、hooks['1002']=1、waiting=['1002']，结论通过。整体命令 pytest grading student_tests -q，实现与结果文件齐备时为 52 passed，文档补齐后为全绿。

## TDD记录一

被测功能是 ResourcePool.acquire 的原子性，测试文件 student_tests/test_resource_competition.py::test_partial_acquire_leaves_nothing_behind。预期：先让 A 占住 user:1001 与 trunk:T1，再让 B 申请 ['user:1002','user:1001','trunk:T2'] 必须整笔失败，失败后 owners 仍严格等于 {'user:1001':'A','trunk:T1':'A'}，既不能残留 'user:1002' 也不能残留 'trunk:T2'，最后 release('A') 应返回 2。实际（基线）：运行命令 .\.venv\Scripts\python.exe -m pytest student_tests -q -p no:cacheprovider 得到 2 failed in 0.33s，两条用例都在 s.run(800) 处以 NotImplementedError: 请完成实验四任务 失败，日志保存为 docs/tdd/tdd1_fail.log，对应提交 5268586（测试入库、实现仍为 stub）。通过：实现两段式申请后重跑同一条命令，结果为 2 passed in 0.33s，日志 docs/tdd/tdd1_pass.log，对应提交 9ad46b1。结论：该测试确实先失败后通过，失败原因与修复点一致。

## TDD记录二

被测功能是"第二通打向已接通分机时不得破坏原有话路"，测试文件 student_tests/test_resource_competition.py::test_busy_call_does_not_damage_connected_call。预期：1001—1002 在 800ms 接通后，1003 拨 1002 应只得到 USER_BUSY，C1 必须保持 CONNECTED，owners 与失败前逐键相同，pairs 仍为 1，C2 话单 duration_ms 为 0，并且 C1 的字节仍能互换（out[0,1] 等于 f[0,2]）。实际（基线）：与记录一同一次运行即失败，卡在 s.run(800) 的 NotImplementedError，失败输出见 docs/tdd/tdd1_fail.log，提交 5268586。通过：实现 Project 的 OFFHOOK／DIGIT／finish 之后重跑 pytest student_tests -q，得到 2 passed，随后补入第三条独立用例 test_trunk_reuse_after_cancel（验证振铃取消后 trunk:T1 立刻可被 1002 复用、话单时长 0），三条一起为 3 passed in 0.36s，通过节点提交 9ad46b1。命令与日志同上，结论：忙时保护与中继复用两条风险均有真实断言覆盖。
