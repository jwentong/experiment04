# SPEC

## 用户与场景
使用者是学习现代交换原理的学生与课堂演示者。系统面向 8 个本地分机（1001—1008，链路 0 的 TS1—TS8）和 2 条模拟出局中继（T1/T2，链路 1 的 TS9/TS10），由浏览器操作台或确定性场景脚本产生摘机、拨号、应答、挂机、推进时间等事件。典型场景包括本地分机互拨、拨 9 开头四位号码出局、两通并发呼叫、第三条出局呼叫遇到中继全忙、被叫忙、自呼、非法号码、收号超时、无人应答、振铃取消、交换网络拒绝、重复采样以及释放后复用；每个场景都要能通过话单、资源归属和 T/S 交换字节复核。

## 范围与约束
本人只实现 src/routing.py、src/resources.py、src/project.py、src/records.py 四个文件，不修改 kernel.py、config.py、switch_*.py、scenarios.py、server.py、grading 与自动化脚本。全部时间使用整数毫秒的逻辑时钟和事件队列，不使用线程、真实 sleep 或网络。号码表、中继表、路由表必须从传入参数或 Kernel 的配置读取，不能写死 1001、1002 或 9001。外线只是可手动应答的模拟端点，不接真实电话网。结果文件必须由本机实现真实运行生成，禁止把场景结果硬编码。

## 关键决策
号码分析采用“完整本地号码优先、其次按 length 相等且前缀匹配的路由取最长前缀”的判定顺序；没有完整匹配但用户号或路由前缀仍可能扩展时返回 INCOMPLETE。资源池采用先全检后写入的原子申请，避免部分占用；相同 call_id 重复申请视为成功，释放只删除本呼叫的资源。接续控制用 COLLECTING→RINGING→CONNECTED→ENDED 状态机，超时用 token 代次与 timer_kind 双校验，旧超时直接忽略；finish 只执行一次并写一条话单。统计直接从 calls、records、owners 实时汇总，接通率分母为全部呼叫尝试。仍摘机的本地用户进入 waiting 集合，只有真实 ONHOOK 才恢复空闲。

## 验收标准
① 运行 .\.venv\Scripts\python.exe -m pytest grading/test_routing.py grading/test_resources.py 全部通过；② 运行 .\.venv\Scripts\python.exe -m pytest grading student_tests -q 全部通过；③ 运行 .\.venv\Scripts\python.exe -m src.run_experiment 输出 20/20，并在 results 下生成 scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png 五个文件；④ 本地通话帧 0 的 TS1=3/TS2=6 交换后为 TS1=6/TS2=3，外线 T1 的 TS9 字节 128 与本地 TS1=3 双向可核对，释放后对应时隙为 0xD5；⑤ 中继耗尽场景统计 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2。
