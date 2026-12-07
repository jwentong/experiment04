# SPEC

## 用户与场景

本实验的使用者是现代交换原理课程的本科生，需要在 120 分钟课堂加 6—8 小时课后完成一台“小型数字程控交换机”的整机模型。目标是在实验二的 T/S 交换和实验三的呼叫控制基础上，把“用户事件→号码分析→资源申请→交换话路→话单统计”串成一条可运行、可核对、可自动评分的数据流。典型使用场景有三个。第一，课堂上教师用浏览器操作台演示：选 1001 摘机、输入 1002 拨号、再让 1002 摘机应答，观察状态从 COLLECTING 到 RINGING 再到 CONNECTED，推进逻辑时间后挂机看到话单时长。第二，课后学生用 20 个确定性场景脚本做自动化回归，覆盖本地通话、外线通话、中继耗尽、超时、非法号码、自呼、并发与重复事件。第三，云端评分器在无网络容器中重跑这些场景和我自拟的测试，比对 JSON 结果与逐事件日志。真实证据是 README 第 7 节给出的预期字节、话单时长与占用曲线，以及 examples/teacher_results 下的教师参考输出。

## 范围与约束

范围限定为 8 个本地分机 1001—1008（绑定链路 0 的 TS1—TS8）和 2 条模拟出局中继 T1、T2（绑定链路 1 的 TS9、TS10），每条中继同一时刻只承载一通双向呼叫。外线是手动应答的模拟端点，不接真实电话网，不要求 SIP、麦克风、云端部署、线程或实时调度；所有时间使用非倒退的整数毫秒逻辑时钟。必须严格实现 README 第 3、4 节定义的接口：resolve 返回 kind 为 INCOMPLETE/INVALID/SELF_CALL/LOCAL/TRUNK 的字典；ResourcePool 的 owners 为“资源键→call_id”，acquire 原子、release 只释放本呼叫；Project 继承 Kernel 实现 handle/dial/answer/finish；records 的 make_record/summarize 只对 ENDED 呼叫出话单。只允许修改 src/routing.py、src/resources.py、src/records.py、src/project.py 和在 student_tests/ 下新增测试；不得修改 grading 目录、不得把场景预期写死、不得硬编码 1001 或 9001，因为额外测试会改写号码表与路由表。PCM 使用可核对的字节序列，输入帧 k 在输出帧 k+1 可用。

## 关键决策

第一，号码分析按“完整本地号码 > 完整配置路由”的优先级，从长度最小的前缀开始逐位试算：若当前数字是某个本地用户且非本机，返回 LOCAL/SELF_CALL；若是某条 prefix 匹配且长度吻合的配置路由，取最长前缀返回该路由的 kind 与 group；若存在无完整匹配但仍可能形成合法号码的配置路由，则返回 INCOMPLETE 继续收号；否则 INVALID。这样能同时满足 test_longest 的“最长前缀”和 test_configured 的“改表后 2002 认作本地”。第二，资源申请采用“先全检查、后一次性写入”的原子策略，重复键直接抛 ValueError，同呼叫重复申请成功、被他人占用则整体失败且字典不残留半占。第三，接续时先由 ResourcePool 申请用户/中继业务资源，再调用 connect_pair 建立 T/S 映射，任一失败都要回滚资源，因此“网络拒绝”只结束当前呼叫、绝不破坏其他已接通呼叫。第四，finish 设计成幂等的终态写入：首次断开话路、释放全部归属、取消计时、标记 ENDED 并写一条话单，之后直接返回；结束前把仍保持摘机（hooks=1）且曾由本呼叫占用的本地分机加入 waiting 集合，绝不强行把对端 hooks 改成 0，这符合 README“仍摘机的用户进入 waiting”的要求。第五，token 采用单调递增计数，每个改变计时阶段的动作都 cancel 一次，旧 token 的 TIMEOUT 因 token 或类型不符而保持原状，保证旧定时器不干扰新状态。

## 验收标准

验收以可执行命令和可核对文件为准，全部满足才算完成。其一，`python -m pytest grading/test_routing.py grading/test_resources.py -q` 通过，覆盖本地号、前缀、非法、自呼、最长前缀、改表；`python -m pytest grading/test_records.py -q` 覆盖应答时长、未应答为零、0ms 应答、拒绝非 ENDED、零统计与分母。其二，`python -m pytest grading/test_project.py -q` 的 20 个场景全部通过；`python -m src.run_experiment` 输出“20/20 scenarios passed”并生成 results/ 下 5 个文件。其三，`python -m pytest grading student_tests -q` 全绿，其中 student_tests 至少 2 个测试且真实调用 Project/ResourcePool 等接口。其四，人工核对 README 第 7 节：本地通话帧 0 目的 TS1=6、TS2=3；外线 T1 输入 128、1001 接收 128；trunk_exhaustion 统计为 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、原因仅 NO_TRUNK；trunk_reuse 占用曲线为 0、1、0、1。其五，浏览器打开 http://127.0.0.1:8040，1001 拨 1002、1002 应答显示 CONNECTED，推进 1 秒后 1001 挂机话单 duration_ms=1000，1002 仍在 waiting 直到再挂机。其六，五份过程文档结构与证据字段齐全，本地运行 `python -m grading.run_grading --local` 报告实验部分满分。
