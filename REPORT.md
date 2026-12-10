# 实验四报告

## 原理与手算

整机的数据流是“事件 → 号码分析 → 资源申请 → T/S 交换 → 话单统计”。逻辑时钟按 (time_ms, 入队序号) 串行派发事件，因此同一毫秒的事件顺序由 enqueue 顺序决定。号码分析先判断是否 ASCII 数字，再查找完整本地号，最后在“前缀匹配且长度等于 length”的路由中取最长前缀；只有 OUT 组有中继，其他组直接结束为 NO_ROUTE。资源池用“资源键 → call_id”记录归属，用户键是 user:1001，中继键是 trunk:T1，申请时先全查再一次性写入。

手算本地通话：1001 占链路 0 的 TS1，1002 占 TS2。拨完 1002 后 reserve 成功进入 RINGING，被叫摘机时 connect_pair 写入 T0[2]=1、T0[1]=2 和 S(0,2)=0、S(0,1)=0。取帧 0，输入 TS1=3、TS2=6，经过 T 单元互换再经 S 单元在链路 0 内部自环，输出帧 TS1=6、TS2=3，且比输入帧晚一帧。手算出局：1001 占用 T1，T1 绑定链路 1 的 TS9；帧 0 上 TS9 的字节是 101+9×3=128，交换后 1001 的 TS1 收到 128，而 TS9 收到 1001 原来的 3。释放时 disconnect_pair 删掉对应 T 表项和 S 表项，输出恢复空闲码 0xD5。

定时器与话单的手算：摘机即 arm DIAL，从摘机起 5000ms 总时长，输入数字不重置；号码完整时 cancel 收号并 arm RING 10000。每次 arm 或 cancel 都让 token 加一，超时事件携带当时的 token，所以 5000ms 的旧收号超时在 400ms 振铃后 token 已经变成 3，到达时必须忽略。话单只在 ENDED 时写一条，duration_ms 等于 end_ms 减 answer_ms，未应答则为 0，0ms 应答（answer_ms=0）也算接通。

## 结果分析

本人实现的 `python -m src.run_experiment` 输出 20/20，五个结果文件全部由实跑生成。metrics.json 与手算一致：trunk_exhaustion 场景 attempts=3、answered=2、completed=1、active=2、answer_rate≈0.667、trunks_used=2，结束原因只有 NO_TRUNK，且当前已结束话单总时长为 0，因为两通成功呼叫仍在通话中。cdr.json 里 trunk_reuse 的第一张话单 duration_ms=400（800ms 应答、1200ms 挂断），第二条 9002 呼叫复用了刚释放的 T1。resource_timeline.png 上 resource 占用呈 0、1、0、1 的阶梯，与释放复用的预期形状一致。call_events.jsonl 逐事件记录了时间、hooks、owners、T/S 表与统计，stale_timer 那条事件的 before 和 after 都是 CONNECTED、动作列表为空，证明旧定时器被正确忽略。

## 反例与局限

自拟测试写了三个反例：一是“申请两个资源但其中一个被占”时必须整体失败且不留下另一个键，检查的是原子性，防止出现半占用；二是“中继全忙时第三通被拒”，断言 C3 的 reason 为 NO_TRUNK 且前两通 pairs 仍为 2、两条中继仍归属各自呼叫，防止拒绝新呼叫时误拆已接通话路；三是“接通后旧振铃超时到达”，断言状态仍为 CONNECTED 且 pairs 仍为 1。三个反例都直接调用 Project 和 ResourcePool，不依赖硬编码结果。局限在于：本模型只有 2 条链路、固定 8 分机加 2 中继，T/S 表容量很小，不做多级交换网络的动态选路；外线是可手动应答的模拟端点，不接真实信令，DIAL_TONE、RINGBACK 等只是日志动作而非真实音；逻辑时钟不能反映真实调度抖动；也没有计费、呼叫转移、三方通话等补充业务，交换机故障只用 connect_pair 返回 False 简化成 NETWORK_BUSY。
