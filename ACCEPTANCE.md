# ACCEPTANCE

## 验收对照

1. 号码分析：预期 `pytest grading/test_routing.py` 6 项全通过，`9`/`90`/`900` 判 INCOMPLETE、`9001` 判 TRUNK、`1001` 自呼判 SELF_CALL；实际 6 passed；失败 0；通过 6；命令 `.\.venv\Scripts\python.exe -m pytest grading/test_routing.py -q`；提交 。
2. 资源归属：预期原子申请失败后 owners 完全不变、重复调用 release 返回 0；实际 6 passed；失败 0；通过 6；命令 `.\.venv\Scripts\python.exe -m pytest grading/test_resources.py -q`；提交。
3. 整机接续：预期 20 个场景全 passed，本地 1001↔1002 与出局 1001↔T1 的字节互换正确；实际 20 passed、`20/20 scenarios passed`；失败 0；通过 20；命令 `.\.venv\Scripts\python.exe -m src.run_experiment`；提交。
4. 话单与统计：预期 `duration_ms` 为应答后时长、未应答为 0，统计 8 个字段；实际 6 passed，`cdr.json` 与教师参考逐字段一致；失败 0；通过 6；命令 `.\.venv\Scripts\python.exe -m pytest grading/test_records.py -q`；提交。
5. 结果文件：预期 results 下五个文件齐备且可复算；实际 scenario_results、call_events、cdr、metrics、resource_timeline.png 均生成，metrics 与参考一致；失败 0；通过 5；命令 `.\.venv\Scripts\python.exe -m pytest grading/test_integration.py -q`；提交 。

## TDD记录一

针对话单字段先写断言 `make_record(c)['duration_ms']==400` 且 `callee` 为拨号号码（对应 grading/test_records.py::test_answered_duration）。预期：ENDED 呼叫、answer_ms=800、end_ms=1200 时得到 400；实际：修复前 `make_record` 输出的键是 `bill_ms`，`finish` 也没有把返回值写入 `self.records`；失败：运行该用例报 `KeyError: 'duration_ms'`，已接通却查不到计费时长；通过：改为 `duration_ms` 并把结果 append 进 `records` 后，`pytest grading/test_records.py -q` 得到 6 passed；命令：`.\.venv\Scripts\python.exe -m pytest grading/test_records.py -q`；提交。

## TDD记录二

针对整机挂机释放先写场景断言：主叫 0ms 摘机拨 1002、被叫 800ms 应答、主叫 1200ms 挂机后资源全部释放、`pairs` 为空、只有一条话单且时长为 400（对应 grading/test_project.py::test_local_release）。预期：`not s.pool.owners and not s.tables.pairs and len(s.records)==1 and s.records[0]['duration_ms']==400`；实际：首次运行 `python -m src.run_experiment` 即在该场景抛 `KeyError: 'C1'`，根因是 Project 没有创建 Call、`handle` 按属性取 `e.call` 且调用了 Kernel 不存在的接口；失败：场景执行抛出 `KeyError: 'C1'`；通过：重写 handle/dial/answer/finish 后 20 个场景全部 passed；命令：`python -m src.run_experiment`、`pytest grading/test_project.py -q`；提交。
