# SPEC

## 用户与场景

使用者是课堂上操作交换机的学生和需要复核成绩的教师。系统提供 8 个本地分机 1001—1008（链路 0 的 TS1—TS8）与 2 条出局中继 T1、T2（链路 1 的 TS9、TS10），外线是可手动应答的模拟端点，不接真实电话网。学生通过浏览器操作台或场景脚本制造事件：摘机、逐位拨号、被叫摘机应答或外线应答、主叫挂机、被叫挂机、外线挂机、收号超时与振铃超时。教师要能用同一组事件序列复现同样的呼叫状态、资源归属、交换表与话单。因此系统必须记录每一次事件后的快照，包括呼叫列表、各分机摘挂机状态、等待挂机集合、资源归属、T/S 控制表、话单与统计，供人工核对。

## 范围与约束

范围是号码分析与路由、资源申请与回收、本地与出局接续、释放与超时清理、话单与运行统计、20 个验收场景以及五个结果文件的导出。不做真实语音编解码、SIP 与七号信令、多进程或实时调度、数据库持久化。约束有四条：所有时间使用整数毫秒的逻辑时钟，事件时间不得倒退；每次操作必须调用真实的 Project 状态，禁止把场景结果写死；学生只提交 routing.py、resources.py、records.py、project.py 四个源码文件，辅助函数只能写在这四个文件内部，云端不收集额外文件；收号时限 DIAL 为从摘机起 5000ms 的总时限，输入数字不重置，振铃时限 RING 为 10000ms，同一毫秒的事件按入队顺序处理。

## 关键决策

第一，routing.resolve 做成无副作用的纯函数，输入号码、主叫、用户表与路由表，只返回判定结果，便于用六条用例单独验证。第二，资源键统一为 `user:1001` 与 `trunk:T1`，值是 call_id，话路连接也直接用 call_id 作 connection_id，使资源、话路、话单三者的归属键一致，释放时只需一个键。第三，acquire 先遍历全部键确认都没有被其他呼叫占用，再统一写入，避免"占到了用户却没占到中继"的半占用。第四，定时器用单调递增的 token 加 timer_kind 双重校验，旧事件的 token 对不上就丢弃，不需要从队列里删除事件。第五，finish 做成幂等，重复调用只返回 False，保证重复释放只写一条话单。第六，仍处于摘机状态的本地用户只加入 waiting 集合，不强行修改 hooks，等待真实 ONHOOK 后才恢复可用。第七，出局按 sorted(trunks) 顺序尝试 T1、T2，保证同一场景每次运行的选路结果一致。

## 验收标准

第一，`python -m src.run_experiment` 输出 20/20，`results/scenario_results.json` 逐项 passed 为 true。第二，`pytest grading/test_routing.py grading/test_resources.py` 共 12 项通过。第三，`pytest grading/test_records.py` 6 项通过，`pytest grading/test_project.py` 20 项通过。第四，`pytest grading/test_integration.py` 5 项通过，要求 results 下五个文件与 run_all 重跑结果完全一致。第五，`student_tests` 至少 2 个自拟用例且可独立运行，`grading/test_student_submission.py` 通过。第六，手算核对：本地 PCM 帧 0 的 TS1=3、TS2=6 交换后为 6/3；外线 T1 的 TS9 为 128，1001 收到 128、外线收到 3；释放后输出空闲码 213，即 0xD5。第七，trunk_exhaustion 的统计必须是 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2，唯一结束原因是 NO_TRUNK。第八，操作台走一条完整本地呼叫，推进 1000ms 后主叫挂机，话单 duration_ms 必须为 1000。
