# ACCEPTANCE

## 验收对照

按 `grading/run_grading.py` 的 7 个分组逐项对照，预期、实际与证据如下，结论均为通过。

号码分析（10 分）：预期 6 个用例全过，覆盖完整本地号、前缀收号、非法号码、自呼、最长前缀与自定义号码表；实际执行 `python -m pytest grading/test_routing.py -q` 得到 6 passed，证据 `evidence/grade_core.txt`。

资源池（15 分）：预期 6 个用例全过，重点是原子性、同呼叫重复申请、只释放本呼叫、重复释放为 0、重复键抛错；实际 6 passed，证据同上。

接续业务（20 分）：预期 20 个场景全部通过；实际 `python -m src.run_experiment` 输出 `20/20 scenarios passed`，证据 `evidence/run_experiment.txt`。其中资源耗尽场景统计为 `attempts=3、answered=2、completed=1、active=2、trunks_used=2`，唯一原因 `NO_TRUNK`；释放复用场景占用曲线为 0、1、0、1，第一条话单 400ms。

话单统计（10 分）：预期 6 个用例全过，未应答时长为 0、零尝试不除零、接通率分母为全部尝试；实际 4 个 records 用例与实际话单一致，`results/cdr.json` 与教师参考逐字段相同。

结果导出（10 分）：预期生成 5 个文件且内容可重跑对照；实际 `results/scenario_results.json`、`metrics.json`、`cdr.json` 与参考一致，`call_events.jsonl` 150 行逐行一致，`resource_timeline.png` 为 1500×900 PNG。

自拟测试（5 分）：预期至少两个测试函数、覆盖两个不同反例、可被 pytest 收集并通过；实际 `student_tests/` 下两个文件、4 个测试函数全部通过，证据 `evidence/tdd_green.txt`。

## TDD记录一

要发现的错误：`acquire` 逐个写入字典时，若中途发现某个键被占用，前面已写入的键会残留，导致资源泄漏。

预期：`pool.acquire('C1',['trunk:T1','user:1001'])` 成功后，再执行 `pool.acquire('C2',['user:1002','trunk:T1'])` 应返回 False，且 `owners` 仍为 `{'trunk:T1':'C1','user:1001':'C1'}`；`keys` 中出现重复键时抛 `ValueError` 且不写入任何键。

失败（红）：实现前运行 `python -m pytest student_tests -q`，`test_partial_acquire_leaves_no_residue` 与 `test_duplicate_keys_rejected_without_side_effect` 均失败，报错 `NotImplementedError: 请完成实验四任务`，4 failed in 0.21s，真实输出保存在 `evidence/tdd_red.txt`。

实现：先把所有键检查一遍，只要有一个键被别人占用就返回 False，全部通过后再统一写入；重复键在写入前抛 ValueError。

通过（绿）：重新执行 `python -m pytest student_tests -q`，得到 `4 passed in 0.09s`，证据 `evidence/tdd_green.txt`。

命令：`python -m pytest student_tests -q -p no:cacheprovider`

提交：e819d60

## TDD记录二

要发现的错误：中继全忙时第三通呼叫失败，但实现没有清理干净，或误释放了前两通的中继，导致已接通呼叫被拆掉。

预期：三通呼叫中前两通分别占用 T1、T2 并保持 CONNECTED，第三通以 `NO_TRUNK` 结束；`len(tables.pairs)==2`，`pool.owners` 中 `trunk:T1` 属于 C1、`trunk:T2` 属于 C2，且不含 `user:1003`；PCM 交换后仍满足 `out[0,1]==f[1,9]`、`out[1,9]==f[0,1]`。另外，已接通的本地呼叫在 10400ms 的旧振铃事件到达时仍保持 CONNECTED。

失败（红）：实现前同一批测试的 `test_no_trunk_keeps_connected_calls` 与 `test_stale_dial_timeout_ignored` 在 `s.run(800)` 处抛出 `NotImplementedError`，见 `evidence/tdd_red.txt` 中 4 failed 的记录。

实现：`_seize_trunk` 按 T1、T2 顺序尝试 `acquire`，全部失败才调用 `finish(c,'NO_TRUNK')`；`finish` 只释放本呼叫的键；TIMEOUT 处理同时校验 token 与 timer_kind，旧事件直接返回。

通过（绿）：重跑 `python -m pytest student_tests -q` 与 `python -m pytest grading student_tests -q`，全部通过，`test_no_trunk_keeps_connected_calls` 与 `test_stale_dial_timeout_ignored` 均通过，证据 `evidence/tdd_green.txt`。

命令：`python -m pytest grading student_tests -q -p no:cacheprovider`

提交：e819d60
