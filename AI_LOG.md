# AI_LOG

## 需求澄清
首先明确系统边界：只做 8 分机、2 中继的教学交换机，不接真实电话网，不要求线程和实时调度，所有时间用整数毫秒逻辑时钟。明确必须遵守的接口：resolve 返回 kind 字典并支持动态号码表与路由表；ResourcePool.owners 是资源键到 call_id 的字典，acquire 必须原子；Project 继承 Kernel，状态只有 COLLECTING、RINGING、CONNECTED、ENDED；make_record 仅接受 ENDED 呼叫。还明确云端评分只收集四个源码文件，结果文件需由本人实现重新生成，不能写死场景结果。

## 建议与决策
在号码分析上采纳“完整本地号码优先，其次完整路由匹配选最长前缀，仍可能成号返回 INCOMPLETE，否则 INVALID”的顺序，并拒绝非 ASCII 数字。在资源管理上采纳先检查全部键再一次性写入的方案，重复键直接抛 ValueError，同呼叫重复申请允许成功，release 只删本呼叫资源。在呼叫控制上采纳 finish 幂等设计，首次结束时断话路、释放资源、取消计时、标记 ENDED 并写一条话单，后续调用直接返回；仍摘机本地用户放入 waiting，不强制修改对端 hooks。中继选择按 T1、T2 顺序，振铃阶段即占用，全忙返回 NO_TRUNK 且不影响已有呼叫。

## 失败与修复
开发过程中曾出现资源部分申请失败后 owners 残留半占用的问题，修复方式是在 acquire 中分两阶段处理：先遍历全部 keys 检查是否被其他 call_id 占用，全部通过后再统一写入。还检查了旧 TIMEOUT 事件可能误结束已接通呼叫的问题，修复方式是在 Project.handle 的 TIMEOUT 分支比较事件 token 与 call.token，并核对 timer_kind 与当前状态，不匹配时直接忽略且不修改资源。重复 ONHOOK 和已结束呼叫也通过状态判断避免重复写话单。

## 验证证据
执行资源与路由专项验证：`.\.venv\Scripts\python.exe -m pytest grading/test_routing.py grading/test_resources.py -q`。执行整机场景：`.\.venv\Scripts\python.exe -m src.run_experiment`，20 个场景全部 passed，生成 results 下五个结果文件。执行全量测试：`.\.venv\Scripts\python.exe -m pytest grading student_tests -q`，代码与场景测试通过；补齐过程文档和 student_tests 后再次运行同一 pytest 命令，确认文档占位符检查与自拟测试通过。