# SPEC

## 用户与场景

本机的使用者是课堂演示的同学和课后自测的自己。课堂场景是一台 8 分机、2 中继的教学交换机：1001 摘机拨 1002，1002 摘机后双方进入 CONNECTED，挂机生成话单；1001 拨 9001 走外线，由操作台点“模拟外线应答”接通；两个分机同时打外线会占满 T1、T2，第三通必须被明确拒绝。自测场景还包括主叫取消、被叫忙、号码错误、自呼、收号超时、无人接听、旧定时器、重复采样和释放后复用。

## 范围与约束

本次只做接续数据面与运行记录：号码分析、资源申请与释放、呼叫状态迁移、话单与统计，以及五个结果文件。不做真实电话网、SIP、音频编解码和界面美化；不要求线程或实时调度，时间一律用整数毫秒的逻辑时钟。不能修改 kernel.py、config.py、switch_*.py、scenarios.py、server.py 和 grading，也不能改测试或把预期结果写死；云端评分使用教师版本的这些文件，只收集 routing.py、resources.py、project.py、records.py 四个源码文件。

## 关键决策

资源申请采用“全有或全无”：先遍历所有资源键，只要有一个被其他呼叫占用就立即返回 False，且 owners 保持原状，避免出现占用一半的半连接。中继按 T1、T2 的顺序取第一个空闲者，并在振铃阶段就占用，防止两通呼叫同时抢到同一条中继。号码判定优先完整本地号，其次在“前缀匹配且长度等于 length”的路由里选最长前缀，默认路由是 9 + 长度 4，因此 9001 走 OUT 组。定时器用代次 token 校验，接通或释放时 cancel 让旧事件失效。

## 验收标准

一是 `python -m src.run_experiment` 输出 20/20，并生成 scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png 五个文件。二是中继耗尽场景统计为 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2，结束原因只有 NO_TRUNK。三是释放复用场景中继占用曲线为 0、1、0、1，第一张话单 duration_ms=400。四是本地通话帧 0 的 TS1=3、TS2=6 交换后变成 6 和 3，外线 T1 输入 128、1001 收到 128，释放后输出 0xD5。五是 `pytest grading student_tests` 全绿。
