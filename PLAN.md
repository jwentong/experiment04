# PLAN

## 任务分解
1) routing.resolve：号码分析与最长前缀路由；2) resources.ResourcePool.acquire/release：资源原子申请与释放；3) records.make_record/summarize：话单与统计；4) project.Project.handle/dial/answer/finish：整机业务（摘机、收号、振铃、应答、挂机、超时）；5) 跑通 20 个场景并生成 5 个结果文件；6) 写自拟测试与五份过程文档。

## 先后依赖
先完成 routing 与 resources（project 依赖二者），再写 records（finish 依赖 make_record），最后实现 project 的整机流程；整机流程通过后再运行全部场景、生成结果文件，最后补自拟测试和文档。每步完成后单独运行对应测试，避免一次性改完再排查。

## 阶段验收
路由与资源：`pytest grading/test_routing.py grading/test_resources.py -q` 通过；话单：`pytest grading/test_records.py -q` 通过；整机：`pytest grading/test_project.py -q` 20 项通过；集成：`pytest grading/test_integration.py -q` 通过；最后 `pytest grading student_tests -q` 全部通过。
