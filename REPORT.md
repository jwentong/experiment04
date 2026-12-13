# REPORT

## 原理与手算

整机由四层组成：事件层（摘挂机采样、按键、外线应答/挂机、定时器）、路由层（号码分析）、资源层（用户与中继的独占）、交换层（实验二的单级 T→S）。8 个分机绑定链路 0 的 TS1～TS8，2 条中继绑定链路 1 的 TS9、TS10，因此本地呼叫只改链路 0 的时隙，出局呼叫要跨到链路 1。输入帧 k 的交换结果在输出帧 k+1 可用，一帧延迟固定。

**路由手算**：拨 `1`、`10`、`100` 都是本地号码前缀，返回 INCOMPLETE；`1002` 命中号码表且不是自己，返回 LOCAL；`1001` 是主叫自己，返回 SELF_CALL；`9`、`90`、`900` 仍可能长成 `9001`，返回 INCOMPLETE；`9001` 长度 4 且以路由前缀 9 开头，返回 TRUNK/OUT；`7`、`1009`、`90011` 命中不了任何可能，返回 INVALID。

**资源手算**：1001 摘机先占 `user:1001`；拨完 1002 再占 `user:1002`，两个键要么同时成功要么都不写。出局呼叫占 `user:1001` 与 `trunk:T1`；第二通占 `T2`；第三通两个中继键都被占，返回 NO_TRUNK，且第三通的 `user:1003` 必须随 finish 释放，最终 owners 仍是 4 个键。

**PCM 手算**：`sample_frame(0)` 的字节公式为 `(link×101 + slot×3 + frame×17) mod 256`。本地通话中 1001 在链路 0 的 TS1，值为 0×101+1×3=3；1002 在 TS2，值为 6。接通后输出帧 1 的 TS1 读到 6、TS2 读到 3。出局通话中 1001 仍为 3，中继 T1 在链路 1 的 TS9，值为 1×101+9×3=128；交换后输出链路 0 的 TS1 应读到 128，输出链路 1 的 TS9 应读到 3。挂机后 `disconnect_pair` 删除双向 T/S 映射，两个位置回到空闲码 0xD5。

**话单手算**：800 ms 应答、1200 ms 挂机，`duration_ms = 1200-800 = 400`；若从未应答（如 NO_ANSWER），`answer_ms` 为 null、时长为 0；应答发生在 0 ms 也是有效应答，时长按 end_ms 计算。

## 结果分析

`python -m src.run_experiment` 输出 `20/20 scenarios passed`，并生成五个文件。逐项核对结果：`scenario_results.json` 中 20 个场景的 passed 全为 true；`call_events.jsonl` 共记录每个事件后的 calls、hooks、waiting、owners、tables、records 与 stats，可直接复算任意时刻的资源归属；`cdr.json` 中 `local_release` 的话单为 answer_ms=800、end_ms=1200、duration_ms=400，而 `no_answer` 的话单 answer_ms 为 null、duration_ms=0；`metrics.json` 与 PRD 完全一致：attempts=3、answered=2、completed=1、active=2、answer_rate=0.6667、trunks_used=2、duration_ms=0、reasons={NO_TRUNK:1}。

`resource_timeline.png` 上半幅是 trunk_exhaustion：0 ms 两通呼叫先后占用 T1、T2，占用数升到 2，第三通在拨号完成时得到 NO_TRUNK，占用保持 2，直到场景结束；下半幅是 trunk_reuse：1200 ms 外线挂机释放 T1，占用从 1 落到 0，1700 ms 新呼叫重新占用 T1，2100 ms 应答，曲线为 0、1、0、1，与 PRD 预期一致。字节方面，local_pcm 与 trunk_pcm 两个场景分别验证了本地 3↔6 与跨链路 3↔128 的交换，释放后对应输出为 0xD5。

## 反例与局限

**反例一（路由配置歧义）**：给 `resolve` 传入两条前缀与长度都相同的路由，原实现会静默地按最长前缀取第一条，配置错误被掩盖。自拟测试 `test_duplicate_route_config_is_rejected` 期望抛 ValueError，首次运行实际失败（没有抛异常），补充配置校验后通过。**反例二（外线事件越界）**：本地呼叫接通后注入一个外线 HANGUP 事件，原实现会把它当成正常挂机，导致本地通话被错误拆除、并多写一条话单。自拟测试 `test_hangup_only_applies_to_trunk_calls` 期望状态仍为 CONNECTED、pairs 仍为 1、records 为空，首次运行实际为 ENDED，给 `_external` 增加“只有 `call.trunk` 非空才处理外线事件”的判断后通过。

**局限**：本实验用整数毫秒的逻辑时钟与软件事件队列，没有真实 125 μs 帧同步、去抖和采样抖动；外线只是可手动应答的模拟端点，没有真实信令（SIP、No.7）与媒体流；交换网络是单级 T→S，只有 2 条输入/输出链路，固定路径存在内部阻塞且不自动绕路；`WAIT_ONHOOK` 是课堂约定，真实设备会用更细的端口状态机；没有计费出账、号码变换、呼叫转移与多局组网。界面只做课堂演示，未考虑并发用户与部署。
