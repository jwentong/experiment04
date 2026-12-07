# PLAN

## 任务分解
首先实现resolve和ResourcePool，分别完成号码分析和原子资源归属；随后实现make_record、summarize，统一话单与统计口径；再实现Project的摘机、拨号、应答、超时和幂等清理；最后增加两个边界测试，生成运行日志、话单、指标与资源图，并执行全套测试。

## 先后依赖
路由和资源模块相互独立，均先于Project接续；Project依赖路由、资源、交换连接接口和话单；统计依赖话单字段及资源池状态。运行场景和生成结果依赖四个实现模块。新增的两个学生测试分别验证资源申请原子性及中继耗尽不破坏已有呼叫。

## 阶段验收
路由与资源阶段运行grading/test_routing.py和grading/test_resources.py；话单阶段运行grading/test_records.py；接续阶段运行grading/test_project.py。完成后运行src.run_experiment确认20/20并刷新results文件，再运行python -m pytest grading student_tests -q。记录失败和通过的真实命令输出，不以图形相似代替数据核对。
