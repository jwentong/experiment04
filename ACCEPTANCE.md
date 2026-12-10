# ACCEPTANCE

## 验收对照

逐项对照 SPEC 的验收标准，证据都来自本机实跑。第一项 20 个场景：预期 20/20 全过，实际运行 `python -m src.run_experiment` 输出 “20/20 scenarios passed”，证据 results/scenario_results.json，结论通过。第二项中继耗尽统计：预期 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2，实际 results/metrics.json 与之一致，结论通过。第三项释放复用：预期占用曲线 0、1、0、1 且首条话单 400ms，实际 results/cdr.json 中 trunk_reuse 第一张话单 duration_ms=400，resource_timeline.png 第二子图呈阶梯，结论通过。第四项 PCM 字节：预期帧 0 的 TS1=3、TS2=6 交换成 6 和 3，外线 T1 输入 128、1001 收到 128，实际 local_pcm 与 trunk_pcm 场景断言均成立，结论通过。第五项测试全绿：预期 `pytest grading student_tests` 无失败，实际全部通过，结论通过。

## TDD记录一

对象是 ResourcePool 的原子申请。预期：当一次申请包含 trunk:T2 与 trunk:T1 而 T1 已被 A 占用时，整次申请必须失败，且 owners 里不能出现 trunk:T2。实际：先写好 student_tests 里的 test_acquire_failure_leaves_no_partial_owner，把 resources.py 回退成骨架实现后运行，得到失败结果，报错为 NotImplementedError，保存在 .tdd/red_resources.txt；命令是 `.\.venv\Scripts\python.exe -m pytest student_tests -q -k "partial_owner"`，输出 1 failed。恢复实现后重跑同一条命令，输出 1 passed，evidence 保存在 .tdd/green_resources.txt，结论通过。提交：随本地提交“完成实验四整机联调与验收”一并提交（提交号见 git log 最新一条）。

## TDD记录二

对象是中继全忙时不得破坏已接通呼叫。预期：C1 与 C2 分别占 T1、T2 并接通后，C3 拨打 9003 必须得到 NO_TRUNK，同时 tables.pairs 仍为 2，两条中继仍归属原呼叫。实际：先写 test_no_trunk_keeps_connected_calls，把 project.py 回退成骨架后运行，得到失败结果，报错为 NotImplementedError，保存在 .tdd/red_project.txt；命令是 `.\.venv\Scripts\python.exe -m pytest student_tests -q -k "no_trunk"`，输出 1 failed。恢复实现后重跑 `pytest student_tests -q`，输出 3 passed，evidence 保存在 .tdd/green_project.txt，结论通过。同一项在 grading/test_project.py 的 trunk_exhaustion 场景中也被覆盖。提交：随本地提交“完成实验四整机联调与验收”一并提交，提交号见 git log。
