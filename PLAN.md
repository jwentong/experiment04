# PLAN 小型数字程控交换机综合项目

姓名：张志伟　学号：2024280016

## 任务分解
任务按可独立验证的小块拆分。第一块实现routing.resolve，覆盖本地号码、自呼、非法号码、前缀收号与最长前缀路由。第二块实现ResourcePool.acquire和release，重点验证原子申请、重复申请和按归属释放。第三块实现records.make_record与summarize，处理未应答时长为零、零毫秒应答和统计分母。第四块实现Project.handle、dial、answer、finish，把摘机、收号、振铃、应答、挂机、超时串成状态机。最后完成场景联调、结果导出、自拟测试和五份过程文档。

## 先后依赖
号码分析和资源池是接续模块的前置条件，必须先通过各自的单元测试，Project才能稳定调用。话单模块依赖Call的ENDED状态和answer_ms字段，应在finish之前完成。接续模块完成后才能运行scenarios中的二十个场景；场景全部通过后才能生成可信的results文件。自拟测试依赖资源池和Project，文档中的证据依赖测试与运行结果，因此文档放在最后整理。每一步都先运行最小相关测试，再做下一步。

## 阶段验收
路由与资源阶段运行python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q，验收标准为十八项全部通过。接续阶段运行python -m pytest grading/test_project.py -q，验收标准为二十个场景全部通过。整机阶段运行python -m src.run_experiment，验收标准为输出20/20并生成scenario_results.json、call_events.jsonl、cdr.json、metrics.json和resource_timeline.png。最后运行python -m pytest grading student_tests -q，验收标准为评分测试和两项自拟测试全部通过。
