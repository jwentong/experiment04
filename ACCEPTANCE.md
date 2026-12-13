# ACCEPTANCE

## 验收对照

预期：20 个场景全部通过并导出五个结果文件。实际：运行 src.run_experiment 输出 20/20 scenarios passed，results 下五个文件齐全。证据：results/scenario_results.json 中 passed 与 total 均为 20。结论：通过。

预期：中继耗尽场景统计为 attempts=3、answered=2、completed=1、active=2、answer_rate 为 2/3、trunks_used=2，唯一结束原因 NO_TRUNK。实际：results/metrics.json 与手算一致。命令：.\.venv\Scripts\python.exe -m src.run_experiment。结论：通过。

预期：本地通话帧 0 的 TS1 与 TS2 互换，外线 T1 输入 128，释放后输出 0xD5。实际：交换后 TS1 为 6、TS2 为 3，1001 收到 128，外线 TS9 收到 3，释放后输出 0xD5。结论：通过。

## TDD记录一

预期：resolve 对空串、1、10、100、9、90、900 都返回 INCOMPLETE，对 7、1009、90011、9x01 返回 INVALID。

实际失败：第一次运行 pytest grading/test_routing.py -q 时 test_prefix 失败，90 被判成 INVALID，原因是前缀判断写成了 prefix.startswith(digits)，方向反了。

通过：把判断改为 digits.startswith(prefix) 并且长度不超过路由长度后，18 passed。

命令：.\.venv\Scripts\python.exe -m pytest grading/test_routing.py -q。提交：见本次提交说明。

## TDD记录二

预期：20 个整机场景全部通过，呼叫编号与场景使用的 C1、C2、C3 一致。

实际失败：运行 pytest grading/test_project.py -q 时 20 failed，全部是 KeyError: 'C1'，因为编号生成成了 C0001，场景按 C1 取呼叫；同时拨号位取自错误的事件字段，数字根本没被收下。

通过：把编号改为 C%d，数字事件改为按分机号关联仍在收号的呼叫后，20 passed。

命令：.\.venv\Scripts\python.exe -m pytest grading/test_project.py -q。提交：见本次提交说明。
