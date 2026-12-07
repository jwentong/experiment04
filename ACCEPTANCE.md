# ACCEPTANCE

## 验收对照

逐项对照SPEC的验收标准，结果全部通过。路由与资源：命令python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q，实际18 passed，预期18项通过，结论通过。整机场景：命令python -m pytest grading/test_project.py -q，实际20 passed，预期20个场景全部通过，结论通过。联调产物：命令python -m src.run_experiment，实际输出20/20 scenarios passed并生成scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png，预期五件产物齐全且20/20，结论通过。字节与话单：本地通话TS1、TS2由3、6变为6、3，外线T1字节128到达1001、外线TS9收到3，释放后为213即0xD5，trunk_reuse的C1时长400ms，预期与此一致，结论通过。统计：metrics.json为attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、duration_ms=0、reasons仅NO_TRUNK，与PRD给出的数值一致，结论通过。全量测试：命令python -m pytest grading student_tests -q全部通过，结论通过。

## TDD记录一

目标：验证“中继全忙时第三通呼叫被拒绝，且不得破坏已接通的两通呼叫”。预期：C3的reason为NO_TRUNK，C1、C2仍为CONNECTED，pool.owners在第三通前后完全相等。失败：先写测试student_tests/test_my_case.py中的test_no_trunk_keeps_connected_calls，此时四个模块尚未实现，命令python -m pytest student_tests -q得到3 failed，失败原因是src/project.py:25的handle抛出NotImplementedError: 请完成实验四任务，测试确实先失败而不是事后补写。实现：完成routing、resources、project、records四个文件后，命令python -m pytest student_tests -q变为3 passed，其中该用例通过。提交：失败状态提交6d7a69c（添加规格、计划与TDD失败用例），实现通过提交f3b681a（实现路由、资源原子申请、接续与话单），失败与通过的输出分别保存在本机tdd_red.log与tdd_green.log。

## TDD记录二

目标：验证“外线挂机释放后资源必须全部归还，并且重复finish不得写第二条话单”。预期：接通后pool.owners长度为2，HANGUP后owners为空、records长度为1、duration_ms为400；再次调用finish后records仍为1。失败：同一测试文件中的test_release_returns_all_resources_and_one_record在未实现时同样失败，命令python -m pytest student_tests -q输出3 failed，报NotImplementedError，失败信息真实保留。修复过程：第一版finish没有幂等判断，重复释放会追加第二条话单；增加“c.state == 'ENDED' 直接返回”后重跑该用例通过。通过：命令python -m pytest student_tests -q为3 passed，同时python -m pytest grading/test_project.py -q的duplicate_release场景也通过，证明幂等在同一实现上成立。提交：实现提交f3b681a，最终结果与文档提交在同一个分支上，命令python -m pytest grading student_tests -q全部通过。
