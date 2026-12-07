# ACCEPTANCE：预期、实际与证据

## 验收对照
以下对照均针对当前本地实现。预期来自任务书，实际来自运行输出与浏览器状态；早期失败保留在TDD章节，不能用最终通过结果覆盖失败历史。提交字段：未提交，由本人后续执行全部提交操作；没有此次开发的commit、push、PR或云端评分编号。

| 项目 | 预期 | 实际 | 证据路径 | 结论 |
|---|---|---|---|---|
| 规格与计划先行 | 实现前明确场景、依赖、约束和可检查条件 | 已先创建SPEC与PLAN，再逐模块实现 | SPEC.md、PLAN.md、阶段日志 | 通过 |
| 号码分析 | 本地优先、最长前缀、ASCII输入、可修改配置 | 教师6项及自拟2项通过 | evidence/routing.log | 通过 |
| 原子资源 | 冲突不写入、重复键报错、仅释放本人归属 | 资源6项及自拟2项通过 | evidence/tdd01_resources_green.log | 通过 |
| 话单统计 | 仅ENDED可写，0ms应答有效，全部尝试为分母 | 6项通过 | evidence/records.log | 通过 |
| 整机20场景 | 场景20/20，真实交换表与PCM | 20/20 | evidence/scenarios_final.log、results/scenario_results.json | 通过 |
| 五项运行产物 | 由本人实现生成，可重跑对照 | JSON、JSONL、CDR、指标及PNG已生成 | results/目录、grading/test_integration.py | 通过 |
| 中继耗尽指标 | 3次尝试，2次应答，1结束，2活动，2条占用，接通率2/3 | 各项一致，原因仅NO_TRUNK，结束时长0 | results/metrics.json | 通过 |
| 中继释放复用 | T1占用0→1→0→1，首条话单400ms | 400ms占用，1200ms释放，1700ms复用 | results/call_events.jsonl、results/cdr.json、results/resource_timeline.png | 通过 |
| PCM与帧延迟 | 本地6/3、外线128/3、释放后0xD5，k+1输出 | 相应字节与延迟断言成立 | student_tests/test_project_edges.py、evidence/project_edges_green.log | 通过 |
| 浏览器本地流程 | 1001呼叫1002，接通后推进1秒，时长1000，1002等待真挂机 | 与预期一致，实际页面与HTTP均验证 | evidence/console_verification.json、evidence/console_local_cdr.png | 通过 |
| 浏览器中继流程 | 第三通NO_TRUNK，前两通不受影响，释放后复用T1 | 与预期一致，T2始终归C2 | evidence/console_trunk_exhaustion.png、evidence/console_trunk_reuse.png | 通过 |
| 自拟反例 | 至少两个有效测试，两个不同竞争或先后组合 | 资源、配置、并发中继、顺序与时限等13项 | student_tests/test_*.py、evidence/final_pytest.log | 通过 |
| 五份过程文档 | 二级标题、最低字数及真实证据字段 | 文档均已形成，最终结构检查见全套测试 | SPEC.md、PLAN.md、REPORT.md、AI_LOG.md、ACCEPTANCE.md | 通过 |
| 全套公开及自拟测试 | 全部通过 | 以最终原始pytest摘要为准 | evidence/final_pytest.log、evidence/final_pytest.xml | 通过 |
| 姓名学号及远端提交 | 按用户指示保留本人处理 | 身份未提供；git add/commit/push、PR均未执行 | REPORT.md实验信息、Word封面 | 本人后续办理 |

## TDD记录一
功能：资源原子申请与归属隔离。预期：已有呼叫占用T1时，新呼叫同时申请空闲用户和T1必须失败，owners与申请前完全一致；失败后的release返回0；另一条中继仍可独立申请；释放旧呼叫不能删除新呼叫的资源。重复键即使来自迭代器也应先报ValueError，不改原表。

失败命令：`.\.venv\Scripts\python.exe student_tests/capture_run.py evidence/tdd01_resources_red.log -m pytest student_tests/test_resources_atomic.py -q`。实际：2 failed，退出码1，均在初次acquire调用遇到NotImplementedError，尚未进入冲突断言，未伪称断言已被运行。失败证据：evidence/tdd01_resources_red.log及同名JSON。

实现：将keys先物化并查重，检查所有已有归属，只有全部可用时一次写入；release收集该call_id的键再删除。通过命令：`.\.venv\Scripts\python.exe student_tests/capture_run.py evidence/tdd01_resources_green.log -m pytest student_tests/test_resources_atomic.py grading/test_resources.py -q`。实际：8 passed，退出码0。通过证据：evidence/tdd01_resources_green.log。提交：未提交，由本人后续操作，无提交编号；原始红、绿日志记录实际时间顺序。

## TDD记录二
功能：两条中继接通后，第三通失败不得破坏已有通话，释放后可复用。预期：C1、C2先CONNECTED，C3为NO_TRUNK，资源归属、pairs和双向PCM保持原样；C1外线挂机后，新分机C4占用T1，C2继续持有T2。此反例可发现全局清空资源、错误复用已占用中继、仅保持状态而丢失交换表等错误。

失败命令：`.\.venv\Scripts\python.exe student_tests/capture_run.py evidence/tdd02_project_red.log -m pytest student_tests/test_project_contention.py -q`。实际：1 failed，退出码1，Project.handle在首次OFFHOOK事件抛NotImplementedError，证据evidence/tdd02_project_red.log；此时资源、路由和话单已完成。实现四状态控制、资源归属、双向接续、超时校验和幂等结束后，通过命令：`.\.venv\Scripts\python.exe student_tests/capture_run.py evidence/tdd02_project_green.log -m pytest student_tests/test_project_contention.py grading/test_project.py -q`。实际：21 passed，退出码0，证据evidence/tdd02_project_green.log。提交：未提交，由本人后续操作，无提交编号。

## 补充失败与修复
预期：忙碌目标属于其他活动呼叫，失败清理不得把该目标加入waiting。实际失败：waiting为{1002,1003}，预期只有{1003}。失败命令：`.\.venv\Scripts\python.exe -m pytest student_tests/test_project_edges.py::test_busy_failure_does_not_mark_another_calls_peer_waiting -q`，保存于evidence/busy_waiting_red.log。修复finish改按实际user资源归属收集本次参与者，而非直接遍历callee号码。通过命令：`.\.venv\Scripts\python.exe -m pytest student_tests/test_project_edges.py student_tests/test_project_contention.py grading/test_project.py -q`，29 passed，证据evidence/project_edges_green.log。提交：仍未提交。

## 最终复核
路由资源联合命令：`.\.venv\Scripts\python.exe -m pytest grading/test_routing.py grading/test_resources.py -q`，实际12 passed。场景命令：`.\.venv\Scripts\python.exe -m src.run_experiment`，实际20/20。操作台验证命令：`.\.venv\Scripts\python.exe student_tests/verify_console.py`，真实Edge浏览器完成规定本地与外线按钮流程，0项页面异常；结束时只停止本脚本启动的本机服务。全套命令：`.\.venv\Scripts\python.exe -m pytest grading student_tests -q`，最终输出见evidence/final_pytest.log。本地评分命令：`.\.venv\Scripts\python.exe -m grading.run_grading --local`，仅核查公开规则，不等同教师云端成绩。Word报告按学生模板填写并插入真实图表、截图，与五份Markdown一并复制到指定目录。
