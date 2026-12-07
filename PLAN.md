# PLAN

姓名：卢学翔　学号：2024280318

## 任务分解

把整机拆成六个可独立验收的小任务，逐个由 AI 只改一个文件、我读代码后跑测试。T1 号码路由 src/routing.py：数字合法性、本地全匹配、长度等于 length 的最长前缀、INCOMPLETE 与 INVALID 的边界。T2 资源池 src/resources.py：两段式原子申请、重复申请幂等、按 call_id 释放并返回数量。T3 话单与统计 src/records.py：只接受 ENDED、未应答时长记 0、接通率分母为全部尝试。T4 接续业务 src/project.py：OFFHOOK 建呼叫并 arm DIAL 5000、DIGIT 收号、完整号码后占用被叫或中继并 arm RING 10000、接通/挂机/超时/旧 token 六类处理。T5 联调与证据：跑 20 场景、导出五个结果文件并与教师参考结果对照、启动操作台手测本地与出局两条链路。T6 文档与提交：五份过程文档、分支与 PR。

## 先后依赖

T1 与 T2 互不依赖，可并行，但都必须在 T4 之前完成，因为 Project 直接调用 resolve 和 ResourcePool；T3 依赖 kernel.Call 的字段定义，与被叫接续无关，可在 T4 前独立完成。T4 依赖 T1、T2、T3 全部就绪，同时依赖教师提供的 switch_models / switch_connections 才能接通话路。T5 依赖 T4 通过 20 个场景，否则导出的结果没有意义；T5 内部也有顺序：先 pytest grading/test_integration.py 断言结果文件，再跑 src.run_experiment 生成文件，再起 server 手测。T6 最后做，文档中的命令与提交编号必须来自真实执行记录，不能提前编造。

## 阶段验收

阶段一（T1+T2+T3）：命令 pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q，要求 18 项全通过，且我手算核对 90011 判 INVALID、90 判 INCOMPLETE。阶段二（T4）：命令 pytest grading/test_project.py -q，要求 20 个场景全通过；同时用 student_tests 的两条自拟测试确认原子申请与"忙不破坏原呼叫"。阶段三（T5）：命令 python -m src.run_experiment，要求输出 20/20 并生成五个文件；随后逐字段对照 examples/teacher_results 的四个 JSON，要求完全一致；再 python -m src.server 在浏览器手测 1001→1002 得到 duration_ms=1000、三通出局得到 NO_TRUNK。阶段四（T6）：pytest grading student_tests -q 全绿，五份文档字段齐全，PR 标题为"现代交换实验04-卢学翔-2024280318"。
