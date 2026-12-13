# PLAN

## 任务分解
把整机拆成六个可独立验收的小任务。任务一 `src/routing.py::resolve`：实现号码分析与最长前缀路由，输入 digits、caller、users、routes，输出 INCOMPLETE/INVALID/SELF_CALL/LOCAL/TRUNK 字典，验收命令 `pytest grading/test_routing.py`。任务二 `src/resources.py::ResourcePool`：实现 acquire/release 的原子申请、幂等重复申请、重复键抛错、只释放本呼叫资源，验收命令 `pytest grading/test_resources.py`。任务三 `src/records.py::make_record/summarize`：只对 ENDED 呼叫写话单、未应答时长为 0、统计 attempts/answered/completed/answer_rate/active/trunks_used/duration_ms/reasons，验收命令 `pytest grading/test_records.py`。任务四 `src/project.py::Project`：实现 handle/dial/answer/finish 的状态机与 T/S 交换连接，验收命令 `pytest grading/test_project.py`。任务五 `student_tests/test_my_cases.py`：至少两个自拟测试，覆盖资源原子性与中继耗尽不破坏原呼叫。任务六运行整机与导出结果，并撰写 SPEC/PLAN/REPORT/AI_LOG/ACCEPTANCE 五份文档。

## 先后依赖
路由和资源是两个叶子模块，没有相互依赖，应最先实现并各自单测通过。records 依赖 kernel.Call 的字段定义，但只读取字段不依赖业务逻辑，可在资源之后并行完成。project 依赖前三者：handle 调用 resolve 与 ResourcePool，finish 调用 make_record，dial/answer 还要调用 switch_connections.connect_pair/disconnect_pair，因此必须等路由、资源、话单、交换模块都就绪后再做。student_tests 与 run_experiment 依赖 project 完成，属于联调阶段。五份文档中的 REPORT 与 ACCEPTANCE 依赖最终运行结果与 TDD 证据，应放在最后撰写。

## 阶段验收
第一阶段验收：routing、resources、records 三组公开测试全部通过（共 18 项）。第二阶段验收：project 的 20 个场景测试全部通过，且 `python -m src.run_experiment` 输出 20/20 并生成五个结果文件。第三阶段验收：自拟测试至少两个、运行 `pytest grading student_tests` 全部通过，resources 与 records 的 TDD 红绿证据留存。第四阶段验收：五份 Markdown 文档结构完整、各章节字数达标、无占位提示，results 与 docs 内容一致；最后把四个源码文件、两个自拟测试、五个结果文件和五份文档提交并创建 PR。
