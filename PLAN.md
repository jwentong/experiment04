# PLAN

## 任务分解

把整机拆成五个小任务：一是号码分析 resolve，负责合法性与最长前缀路由；二是资源池 acquire 与 release，负责归属管理和原子申请；三是 Project 的接续状态机，覆盖摘机收号、振铃、应答、挂机与超时；四是话单与统计 make_record 与 summarize；五是 20 个场景联调与结果导出。

每个任务都限定只改一个文件，改完立刻运行对应测试，不把多个任务的改动混在一次提交里。

## 先后依赖

路由与资源池不依赖其它模块，最先做；接续状态机同时依赖这两者，必须排在其后；话单依赖接续产生的 ENDED 呼叫，排在第四；场景联调与结果导出最后做，因为它依赖前四项全部正确。

统计函数 summarize 会被 Kernel.snapshot 调用，因此它的参数顺序必须在写接续之前就与 kernel.py 对齐，否则整机统计一运行就报错。

## 阶段验收

路由阶段：运行 pytest grading/test_routing.py 全部通过，并用修改号码表的用例确认没有写死 1001 与 9001。

资源阶段：运行 pytest grading/test_resources.py 全部通过，重点检查申请失败后池中是否残留键。

接续阶段：运行 pytest grading/test_project.py，20 个场景全部通过，并手动核对 C1、C2、C3 的状态与原因。

统计与联调阶段：运行 pytest grading/test_integration.py 通过，并逐项核对 metrics.json 中的六个统计数字与手算结果一致。
