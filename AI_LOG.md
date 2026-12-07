# AI_LOG

## 需求澄清

实验用户是课程学生和验收教师。按教师 PRD 与仓库 README 明确只在四个源码模块实现业务，用八个分机、两条模拟中继和整数毫秒逻辑时钟复现本地、出局、并发与异常呼叫。以公开测试、实际生成文件和操作台 HTTP 交互作为验收证据。

## 建议与决策

采用教师提供的队列与 T/S 接续框架。归属检查集中在 ResourcePool，话路映射检查交给已提供的 connect_pair，在 Project 中保存仍摘机的等待状态。这样资源释放可按呼叫编号执行，旧定时事件也可通过内核提供的 token 与类型判定。

## 失败与修复

先提交规格和计划，再提交两项自拟测试。虚拟环境依赖复制完成后执行测试，教师骨架的 acquire 和 handle 各抛出一次 NotImplementedError。完成资源批量校验再写入，以及超时与应答事件处理后，用原测试重跑确认两项均通过。

## 验证证据

运行 `python -m pytest student_tests/test_regressions.py -q --tb=short` 留存前后输出，具体提交和结果见 ACCEPTANCE。运行 `python -m src.run_experiment` 生成五项证据并比对样例数据。操作台 HTTP 交互验证了零毫秒应答、1000 ms 通话时长和被叫挂机解除等待。
