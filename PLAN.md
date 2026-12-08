# PLAN

## 任务分解
1 路由：resolve的LOCAL、SELF_CALL、TRUNK、INCOMPLETE、INVALID五类返回与最长前缀选择。2 资源：ResourcePool.acquire原子申请、release按呼叫释放、重复键报错。3 接续：Project.handle、dial、answer、finish串起OFFHOOK、DIGIT、ANSWER、HANGUP、TIMEOUT五类事件。4 统计：make_record与summarize。5 联调：跑20场景、导出results、补自拟测试与五份文档。

## 先后依赖
路由与资源不依赖其它模块，可先做；接续依赖前两者；话单依赖呼叫进入ENDED；results依赖接续全通；文档依赖真实运行输出。禁止先写死场景结果再补实现。每个阶段测试通过后才进入下一阶段，出现失败先定位根因再改代码。

## 阶段验收
路由以grading/test_routing.py的6条为验收；资源以test_resources.py的6条为验收；接续以test_project.py的20个场景为验收；统计以test_records.py的6条为验收；联调要求run_experiment打印20/20且test_integration.py的5条通过；文档由test_report.py校验二级标题、字数与证据字段。
