# ACCEPTANCE 小型数字程控交换机综合项目

姓名：张志伟　学号：2024280016

## 验收对照
预期是路由、资源、话单、接续四组测试全部通过，整机运行20/20并生成五个结果文件。实际运行python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q得到18 passed，运行python -m pytest grading/test_project.py -q得到20 passed，运行python -m src.run_experiment得到20/20 scenarios passed。资源耗尽统计实际为attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、duration_ms=0、reasons仅NO_TRUNK。结论是代码与场景验收一致，结果文件可用于提交。证据路径为results/scenario_results.json、results/call_events.jsonl、results/cdr.json、results/metrics.json和results/resource_timeline.png。

## TDD记录一
预期：资源池申请第二个资源失败时不得留下第一个资源的占用。实际：先把student_tests/test_resource_and_trunk_safety.py放到初始框架运行，得到失败信息NotImplementedError，位置为src/resources.py:10，说明测试能暴露未实现行为。通过：完成两阶段acquire后运行python -m pytest student_tests/test_resource_and_trunk_safety.py -q -k atomic，结果为1 passed。命令为python -m pytest student_tests -q，最终2 passed。提交：实现提交号为4e4e692，提交信息为“完成实验四整机联调与验收”，证据文件保留在student_tests目录。

## TDD记录二
预期：第三通呼叫遇到中继全忙时，前两通已接通呼叫的状态、T/S话路和资源归属都不能被破坏。实际：把同一测试文件放到初始框架运行，得到失败信息NotImplementedError，位置为src/project.py:25，证明该场景在未实现时确实失败。通过：实现Project.handle和dial后运行python -m pytest student_tests/test_resource_and_trunk_safety.py -q -k trunk_exhaustion，结果为1 passed，并核对C1持有T1、C2持有T2、C3原因为NO_TRUNK。命令为python -m pytest grading student_tests -q。提交：实现提交号为4e4e692，与四个源码文件、结果文件和过程文档一并提交到实验四仓库。
