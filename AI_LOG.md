## 需求澄清

与 AI 澄清了整机边界：8 分机绑定链路0的 TS1—TS8，2 中继绑定链路1的 TS9、TS10；时间使用整数毫秒逻辑时钟；finish 必须幂等，只写一条话单；仍摘机的本地用户进入 waiting，不强行改 hooks；中继按 T1、T2 顺序选择，全部占用返回 NO_TRUNK 且不影响已有呼叫。

## 建议与决策

采纳的建议：routing 先判完整本地号再判最长前缀路由，避免 1001 被 9 前缀误匹配；resources 采用"先检查全部键再统一写入"的原子策略；project 的 finish 只把 hooks==1 的用户加入 waiting；records 的 answer_rate 分母用全部 attempts，零尝试返回 0。拒绝的做法：不为通过测试写死 1001 或 9001，不修改 grading 或 scenarios。

## 失败与修复

真实失败记录：初始 `pytest grading/test_routing.py grading/test_resources.py -q` 报 NotImplementedError；替换 records.py 和 project.py 前，`scenario('local_release')` 在 summarize 处报 NotImplementedError；首次全量 `pytest grading student_tests -q` 时 integration 因 results 文件不存在而失败。修复：按接口实现四个源码文件，运行 `python -m src.run_experiment` 生成 5 个结果文件后重跑，46 passed。

## 验证证据

执行命令与结果：`python -m pytest grading/test_routing.py student_tests/test_routing_edge.py -q` 通过；`python -m pytest grading/test_resources.py student_tests/test_partial_acquire.py -q` 通过；`python -m src.run_experiment` 输出 20/20 并生成 5 个文件；`python -m pytest grading student_tests -q` 最终全部通过。操作台手工验证本地通话 duration_ms=1000，出局第三通返回 NO_TRUNK。