# PLAN

## 任务分解
任务一：实现 src/routing.py 的 resolve，完成 ASCII 数字校验、SELF_CALL/INCOMPLETE/INVALID 判定和配置驱动的最长前缀 TRUNK 路由。任务二：实现 src/resources.py 的 ResourcePool.acquire/release，保证原子申请、重复申请成功、按 call_id 精确释放。任务三：实现 src/records.py 的 make_record/summarize，完成话单时长与八项统计。任务四：实现 src/project.py 的 Project.handle/dial/answer/finish，串联摘机、收号、振铃、应答、挂机、超时、话单与资源回收。任务五：运行 run_experiment 生成五个结果文件并与教师参考输出核对。任务六：编写至少两个自拟测试并完成 SPEC、PLAN、REPORT、AI_LOG、ACCEPTANCE 五份文档。

## 先后依赖
routing、resources、records 三个模块彼此独立，可先行完成并通过各自评分测试；records 只依赖 kernel.Call 数据类字段。Project 依赖前三个模块以及 kernel 的 enqueue/run/arm/cancel/snapshot 与 switch_connections 的建路拆路接口，必须最后完成。run_experiment 与操作台依赖 Project 可用；结果 JSON、日志和资源图又依赖 run_experiment。自拟测试与五份文档依赖四个模块联调通过，ACCEPTANCE 中的 TDD 记录还依赖先写测试并保存真实失败、实现后重跑保存成功的两次运行。

## 阶段验收
每阶段都执行可复查命令：路由阶段 .\.venv\Scripts\python.exe -m pytest grading/test_routing.py -q；资源阶段追加 grading/test_resources.py；话单阶段追加 grading/test_records.py；接续阶段运行 grading/test_project.py 的 20 个场景用例。全部模块完成后运行 .\.venv\Scripts\python.exe -m src.run_experiment 要求 20/20，并把 results/call_events.jsonl、cdr.json、metrics.json 与教师 examples/teacher_results 参考逐字段对照；最后 .\.venv\Scripts\python.exe -m pytest grading student_tests -q 全部通过并用 grading/run_grading.py --local 复核分项得分。
