# REPORT

## 原理与手算

本实验把事件、呼叫状态、资源所有权和 T/S 交换放在同一个 Project 中。OFFHOOK 触发新 Call 并占用 user:主叫；DIGIT 追加号码后由 resolve 判断 INCOMPLETE、INVALID、SELF_CALL、LOCAL 或 TRUNK。完整本地号先检查被叫 hooks 和 waiting，再通过 ResourcePool 原子申请 user:被叫；出局号按 T1、T2 顺序申请 trunk 资源。资源申请全部成功后才取消 DIAL 定时器、进入 RINGING 并 arm RING 10000；被叫 OFFHOOK 或外线 ANSWER 后只有 connect_pair 成功才进入 CONNECTED 并记录 answer_ms。finish 第一次执行时断开 T/S、释放资源、取消定时器、写一条话单；重复执行不再改状态或重复写单。

正常本地通话手算：0 ms 1001 摘机并占用 user:1001；100/200/300/400 ms 输入 1/0/0/2，400 ms 申请 user:1002 后进入 RINGING；800 ms 1002 摘机，connect_pair 建立 1001 与 1002 的双向 T/S，answer_ms=800；1000/1200 ms 任一方挂机，end_ms=1200，duration_ms=400。输入帧 0 的 TS1=3、TS2=6，输出帧 1 的 TS1 应取输入 TS2 得 6，输出 TS2 应取输入 TS1 得 3。外线 T1 使用链路 1 的 TS9：1001 拨 9001 并由 ANSWER 应答后，输入 TS9=128 应在输出 TS1 得到 128，输入 TS1=3 应在输出 TS9 得到 3；释放后相关位置回到 IDLE=0xD5。

资源耗尽手算：1001、1002、1003 分别拨 9001、9002、9003，前两通占用 T1、T2 并进入 RINGING；第三通没有可用中继，finish 为 NO_TRUNK，不能影响前两通。统计 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、duration_ms=0，唯一结束原因 NO_TRUNK。

## 结果分析

运行 src.run_experiment 得到 20/20 场景通过。scenario_results.json 中 20 个场景全部 passed=true；call_events.jsonl 记录了每个事件后的 calls、hooks、waiting、owners、tables、records 和 stats；cdr.json 中包含 local_release、peer_release、trunk_release 等结束话单，正常通话 duration_ms=400；metrics.json 与 trunk_exhaustion 的统计完全一致，为 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、duration_ms=0、reasons={'NO_TRUNK':1}。

resource_timeline.png 上半部分是 trunk_exhaustion：两通中继占用保持在 2，第三通被拒绝；下半部分是 trunk_reuse：400 ms 占用 T1、800 ms 应答、1200 ms 外线挂机释放、1700 ms 新呼叫再次占用 T1、2100 ms 应答，占用曲线为 0、1、0、1，第一条话单 duration_ms=400。本地 PCM 场景确认 TS1 与 TS2 双向交换；外线 PCM 场景确认 TS9 的 128 字节与 TS1 的 3 字节双向往返；释放后 pairs 和 owners 都为空，输出回到 IDLE。

## 反例与局限

自拟测试一验证 ResourcePool 的原子性：A 已占用 user:1001 和 trunk:T1 后，B 申请 user:1002 与 trunk:T1 必须返回 False，owners 保持原样；A 重复申请同一组资源应成功且不产生重复项。该测试能发现“先写一部分资源再失败”的实现错误。自拟测试二使用 trunk_exhaustion 场景，验证第三通 NO_TRUNK 时 C1、C2 仍为 CONNECTED，T1、T2 仍分别归属 C1、C2，统计 reasons 只有 NO_TRUNK，能发现中继耗尽时误释放已有呼叫或统计串话的问题。

局限方面，本实验使用逻辑时间和软件事件队列，不模拟真实实时调度、SIP 信令、音频编解码、网络传输或硬件摘挂机；T/S 固定先 T 后 S 单路径，内部阻塞时直接拒绝而不自动绕路；中继是可手动应答的模拟端点，PCM 字节仅用于核对交换位置。真实系统还需要处理时钟漂移、并发竞争、设备故障和更复杂的号码计划。本次主要收获是理解资源所有权、原子申请、事件状态机、话单统计和真实 T/S 数据面之间的完整闭环。
