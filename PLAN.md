# PLAN

## 任务分解

工作拆成五个小任务，每个任务只改一个文件并配一条可执行验收。任务一号码路由：实现resolve的ASCII校验、本地完整号匹配、最长前缀路由、INCOMPLETE与INVALID判定，验收为grading/test_routing.py的6项用例通过。任务二资源池：实现acquire的重复键校验、先检查后写入、同呼叫幂等申请以及release的按呼叫删除，验收为grading/test_resources.py的6项用例通过。任务三话单与统计：实现make_record的ENDED校验、应答时长计算，以及summarize的attempts、answered、completed、active、answer_rate、trunks_used、reasons统计，验收为grading/test_records.py的6项用例通过。任务四整机业务：实现Project.handle、dial、answer、finish，串起摘机、收号、路由、资源、振铃、应答、挂机、超时和话单，验收为grading/test_project.py的20个场景通过。任务五联调与产物：运行src.run_experiment生成20/20和五个结果文件，补两份以上自拟测试，写报告文档，验收为grading与student_tests全部通过并核对metrics.json。

## 先后依赖

任务一与任务二互相独立，可以在同一阶段并行推进，但都必须在任务四之前完成，因为拨号完成时需要resolve给出LOCAL或TRUNK，申请被叫或中继时需要ResourcePool判断占用；任务三依赖Call的字段定义（answer_ms、end_ms、reason、trunk），可以先写测试再随任务四一起联调；任务四依赖前三个任务，且必须复用kernel的事件队列、arm/cancel和connect_pair，不能另建时钟或硬编码场景结果；任务五依赖任务四通过全部20个场景，否则run_experiment会以非零退出码终止。文档顺序上先写SPEC与PLAN并提交，再按TDD先写失败用例，最后补REPORT、AI_LOG、ACCEPTANCE。

## 阶段验收

阶段一（规格与计划）：SPEC.md、PLAN.md完成，四个章节均写清用户、边界、决策与可检查标准，提交编号记录在ACCEPTANCE.md。阶段二（TDD失败）：student_tests写下“中继全忙不破坏已接通呼叫”和“释放归还全部资源且只写一条话单”两个用例，运行python -m pytest student_tests -q必须得到NotImplementedError或断言失败的红色结果，并把真实输出保留下来。阶段三（路由与资源）：运行python -m pytest grading/test_routing.py grading/test_resources.py -q全部通过。阶段四（接续与话单）：运行python -m pytest grading/test_project.py grading/test_records.py -q全部通过。阶段五（联调）：运行python -m src.run_experiment得到20/20，核对五个结果文件与三条字节证据。阶段六（交付）：运行python -m pytest grading student_tests -q全部通过，本地预览grading/run_grading.py --local，提交四个源码文件、五份文档、自拟测试和强制加入的results文件。
