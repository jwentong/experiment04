# REPORT

## 原理与手算

整机数据流是：用户事件进入 Kernel 的事件队列，按整数毫秒排序、同一毫秒按入队顺序出队；`Project.handle` 按事件类型分派，摘机时新建呼叫并占 `user:` 资源、启动 DIAL 计时，收号时逐位追加并调用 `routing.resolve`，号码完整后申请被叫用户或中继、进入 RINGING 并启动 RING 计时，应答时调用 `switch_connections.connect_pair` 建立双向话路，挂机或超时则进入 `finish` 一次性回收。交换原理方面，T 交换只改时隙、S 交换只改链路，控制表统一采用"输出指向输入"的写法。帧 0 的字节由公式 `(link*101 + slot*3 + frame*17) % 256` 生成：1001 位于链路 0 的 TS1，值为 `0*101+1*3+0*17=3`；T1 位于链路 1 的 TS9，值为 `1*101+9*3=128`。接续 1001 与 T1 时，`directions` 生成两个方向：链路 0 的 TS9 取 TS1，即 `t_maps[0][9]=1`、`s_map[(1,9)]=0`；链路 1 的 TS1 取 TS9，即 `t_maps[1][1]=9`、`s_map[(0,1)]=1`。交换后链路 0 的 TS1 取到 128 送给 1001，链路 1 的 TS9 取到 3 送给外线，与 README 预期的 128 和 3 一致；释放后两张控制表清空，输出回到空闲码 0xD5=213。话单方面，`make_record` 只接受 ENDED 呼叫：start_ms 记摘机时刻，answer_ms 记应答时刻，未应答时为 null，duration_ms 等于 end_ms 减 answer_ms，未应答记 0。以 800ms 应答、1200ms 结束为例，时长为 1200 减 800 等于 400ms；0ms 应答也有效，时长等于 end_ms。资源方面，`acquire` 先检查全部键再统一写入，任一键属于其他 call_id 就整体失败且字典保持原状，因此不会留下半占用。

## 结果分析

`python -m src.run_experiment` 输出 20/20，`results/scenario_results.json` 中 20 个场景的 passed 全为 true。`metrics.json` 取 trunk_exhaustion 场景的统计，实测 attempts=3、answered=2、completed=1、active=2、answer_rate=0.6666666666666666、trunks_used=2、duration_ms=0，reasons 只有 `NO_TRUNK: 1`，与 README 给出的预期逐项一致；answer_rate 的分母是全部三次尝试，其中一次因无中继失败，所以是三分之二，而已结束话单总时长为 0 是因为两通成功呼叫仍在进行中。资源阶梯图的上半部分对应 trunk_exhaustion：0ms 三位用户同时摘机，400ms 时 C1、C2 分别占用 T1、T2，占用数升到 2，C3 在 400ms 结束为 NO_TRUNK 并释放自己的用户资源，800ms 两通应答时占用数仍为 2，说明中继在振铃阶段就已占用而不是应答后才占用。下半部分对应 trunk_reuse：400ms 占用 T1，800ms 应答，1200ms 外线挂机释放，占用从 1 落到 0，1700ms 新呼叫再次占用 T1，占用回到 1，2100ms 应答，占用曲线为 0、1、0、1、1，首条话单时长 400ms。PCM 方面，`local_pcm` 的输出链路 0 的 TS1 为 6、TS2 为 3，与输入正好对调；`trunk_pcm` 的输出 1001 收到 128、外线 TS9 收到 3。操作台实测走一条本地呼叫，推进 1000ms 后主叫挂机，话单 duration_ms 为 1000，被叫仍留在 waiting 中，需要自己挂机才能再次使用。

## 反例与局限

反例一，network_failure 场景先在 `t_maps[0][2]` 预置一条占用，再让 1001 拨 1002 并由 1002 摘机应答。此时号码分析与资源申请都成功，但 `connect_pair` 因 TS2 已被占用返回 False，`answer` 立即按 NETWORK_BUSY 结束并清理，说明"资源申请成功"不等于"交换网络可接续"，两者必须分开判断，否则会把话路失败误记成接通。反例二，duplicate_release 场景连续调用三次 `finish`，话单仍只有一条、时长仍为 400ms，说明幂等收尾能兜住重复挂机事件。反例三，stale_timer 场景在接通后把时钟推进到 10400ms，残留的 RING 超时因 token 不匹配被丢弃，已接通呼叫与话路保持不变，说明只用 call_id 关联定时器会在号码变化后误杀呼叫。局限方面：外线只是模拟端点，没有真实语音、SIP 与信令，PCM 字节是人为构造的可核对模式而非真实编码；系统是单进程单实例，没有持久化，重启后状态全部丢失；资源只建模了用户与中继两类，没有考虑多链路级联与更多业务；时钟是离散逻辑时钟，不模拟抖动、排队时延与并发竞争；统计口径只覆盖本进程内的呼叫，不能跨场景累计。
