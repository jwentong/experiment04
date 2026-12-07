# PLAN

## 任务分解
1. 实现 src/routing.py：resolve 号码分析与路由选择（INCOMPLETE/INVALID/SELF_CALL/LOCAL/TRUNK）。
2. 实现 src/resources.py：ResourcePool.acquire/release 原子资源申请与释放。
3. 实现 src/records.py：make_record 话单生成与 summarize 运行统计。
4. 实现 src/project.py：Project.handle/dial/answer/finish 整机呼叫控制与状态机。
5. 运行 grading/test_routing.py、test_resources.py 验证路由与资源。
6. 编写 student_tests/ 至少2个自拟测试，覆盖资源竞争与事件先后反例。
7. 运行 src.run_experiment 生成结果文件与资源占用图。
8. 运行 pytest grading student_tests -q 全量验证，填写五份过程文档。

## 先后依赖
routing.py → project.py（handle 调用 resolve）；resources.py → project.py（handle 调用 pool.acquire/release）；records.py → project.py（finish 调用 make_record）；project.py → 场景测试（run_all 调用 Project）；student_tests → 依赖 project/routing/resources/records 真实接口；结果文件 → 依赖 run_experiment 调用完整 Project 实现。

## 阶段验收
- 阶段1：grading/test_routing.py 全部通过（6个用例）。
- 阶段2：grading/test_resources.py 全部通过（6个用例）。
- 阶段3：grading/test_project.py、test_records.py 全部通过。
- 阶段4：src.run_experiment 输出 20/20，生成 5 个 results 文件。
- 阶段5：pytest grading student_tests -q 全部通过，SPEC/PLAN/REPORT/AI_LOG/ACCEPTANCE.md 通过 test_report.py 结构检查。
