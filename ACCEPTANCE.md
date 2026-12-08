# ACCEPTANCE

## 验收对照
预期：20个场景全通，五个结果文件与规范数值一致，四组评分逐条通过。实际：run_experiment打印20/20 scenarios passed；metrics.json为attempts=3、answered=2、completed=1、active=2、answer_rate=0.6667、trunks_used=2、duration_ms=0、reasons仅NO_TRUNK；resource_timeline下图为0→1→0→1；集成测试5条通过。命令：python -m src.run_experiment 与 pytest grading -q。提交：f583959。

## TDD记录一
预期：两条呼叫共享同一中继键时，后一条必须整体失败，前一条归属不被改动。失败：先写test_atomic_partial_overlap_keeps_pool，运行 pytest student_tests -q 得3 failed，报NotImplementedError at src/project.py:25，即红灯。通过：实现ResourcePool后重跑 pytest student_tests -q 得21 passed，断言owners仍为A的两个键、B的release返回0。命令：pytest student_tests -q。提交：f583959。实际与预期一致。

## TDD记录二
预期：收号数字不重置DIAL总时限，只拨一位9时必在5000ms超时，且业务资源与话路全部清空。失败：实现前该用例随其余两条一起NotImplementedError失败，输出3 failed。通过：实现后断言reason为DIAL_TIMEOUT、owners为空、pairs为空、仅一条话单，pytest student_tests -q 通过。命令：pytest student_tests -q -p no:cacheprovider。提交：f583959。实际与预期一致。
