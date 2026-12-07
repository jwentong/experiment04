# AI_LOG

## 需求澄清

本次实验需要完成号码路由、资源管理、整机呼叫控制、话单统计和场景验证，但教师云端只收集四个指定源码文件，因此实现不能依赖新增源码模块。开发过程必须先完成规格与计划，并对至少两项功能采用真实TDD，保留测试失败、实现修复、重新通过及对应提交编号。最终还需生成五个真实结果文件，完成浏览器操作台验收，并保证教师评分测试与学生自拟测试全部通过。

## 建议与决策

第一项TDD选择资源申请原子性，使用申请前资源表副本验证失败申请不会遗留占用。号码分析没有使用`isdigit()`，而是逐字符限制ASCII数字，避免全角数字被错误接受；路由从传入配置中动态选择最长前缀。话单统计使用`answer_ms is not None`判断应答，避免把0毫秒应答误判为未应答。第二项TDD选择旧DIAL定时器事件，检查事件到达后呼叫状态、资源归属和话单均保持不变。整机完成后又通过本地接续、中继耗尽和中继释放复用三组操作台流程进行人工核验。

## 失败与修复

第一项测试最初因`ResourcePool.acquire()`未实现而失败，随后采用先检查全部资源、再统一写入的两遍式逻辑完成修复。第二项测试最初在0毫秒`OFFHOOK`事件进入`Project.handle()`时触发`NotImplementedError`，之后按照COLLECTING、RINGING、CONNECTED和ENDED状态实现事件处理，并在TIMEOUT处理中同时校验call_id、token、timer_kind和当前状态。操作台首次访问时曾出现页面持续加载，终止原服务器终端并关闭旧页面后重新启动服务，随后页面能够正常进入并完成全部人工操作。

## 验证证据

第一项资源测试由`1 failed in 0.20s`变为`1 passed in 0.03s`，教师资源测试为`6 passed in 0.04s`，失败与通过提交分别为`593c85f`和`b89a4f5`。第二项旧定时器测试由`1 failed in 0.21s`变为`1 passed in 0.08s`，教师整机测试为`20 passed in 0.88s`，失败测试与通过实现提交分别为`873443a`和`69c8846`。运行`.\.venv\Scripts\python.exe -m src.run_experiment`得到`20/20 scenarios passed`，Integration测试为`5 passed in 0.25s`。操作台验证得到本地通话时长1000 ms、第三通出局呼叫NO_TRUNK及C4释放后复用T1。最终命令`.\.venv\Scripts\python.exe -m pytest grading student_tests -q`结果为`52 passed in 0.90s`。