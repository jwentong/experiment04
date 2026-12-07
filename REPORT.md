# REPORT

## 原理与手算
本项目的数据流为：用户hook采样变化产生OFFHOOK/ONHOOK事件，Kernel按逻辑时间与入队顺序调度事件，Project负责号码解析、呼叫状态和资源预留，ResourcePool管理分机与中继归属，T/S交换表建立双向PCM通路，records模块生成话单与统计。COLLECTING、RINGING、CONNECTED、ENDED分别表示收号、振铃、已接通和结束；模拟回铃/振铃阶段只预留资源，不代表PCM已接通，必须由本地被叫摘机或模拟外线ANSWER并且connect_pair成功才记录answer_ms。

原子申请先检查所有资源键，再统一写入owners。若任何键被其他呼叫占用，申请返回False且之前的空闲键仍为空闲。两条中继按T1、T2顺序分配；全部占用时新呼叫以NO_TRUNK结束并写一条零时长话单，不改变已有呼叫。finish只执行一次断开、资源释放、定时器取消和话单写入；仍摘机的双方进入waiting，必须真实ONHOOK才可再次使用。TIMEOUT必须匹配token与timer_kind，取消或过期定时器不能改变当前呼叫。

手算外线T1的双向帧0：本地1001占链路0 TS1，T1占链路1 TS9。按规范外线输入字节为101+9×3=128，接通后1001对应TS1收到外线TS9的128，外线TS9收到1001 TS1的3；输出在输入后一个帧周期可用。800ms应答、1200ms挂机时answer_ms=800、end_ms=1200，duration_ms=1200-800=400。释放后两方向映射和资源归属均清除，相关输出为0xD5。

## 结果分析
运行`python -m src.run_experiment`实际得到20/20场景通过，并生成scenario_results.json、call_events.jsonl、cdr.json、metrics.json和resource_timeline.png。覆盖本地/外线PCM、双向释放、并发本地呼叫、忙线保护、旧定时器、重复事件、中继耗尽与释放复用、非法号码、自呼、收号超时、无人应答、网络拒绝和无路由组。

trunk_exhaustion统计实际为attempts=3、answered=2、completed=1、answer_rate=0.6666666666666666、active=2、trunks_used=2、duration_ms=0，唯一已结束话单原因是NO_TRUNK。两条已应答呼叫仍活动，所以尚无已完成通话时长。trunk_reuse曲线在400ms占用T1、800ms应答、1200ms外线挂机释放、1700ms新呼叫重新占用T1、2100ms应答；第一条话单为400ms。结果日志共150行，保存每个事件后的呼叫、hook、waiting、owners、T/S表、话单和统计快照。

## 反例与局限
自拟测试一先让C1占用trunk:T1，再令C2同时申请空闲user:1001和已占用trunk:T1，检查失败后owners与申请前完全一致，可发现逐项写入造成的资源泄漏。自拟测试二把拨号路由组改为MISSING，拨9001后检查呼叫以NO_ROUTE结束、资源为空且只写一条话单，可发现未知路由未清理主叫资源的问题。两项测试已在首次实现前运行并真实失败，修复后均通过。

本系统是Python逻辑时间和字节序列构成的教学模型，不连接真实中继网，也不模拟硬件时钟漂移、语音编解码、信令丢包和并发线程竞争。中继与分机规模固定，Web操作台只在本机提供单实例交互。后续可以增加可配置端口规模、持久化话单、并发压力测试和更复杂的号码计划，但需保留资源原子性、过期事件保护及双向通路验收。
