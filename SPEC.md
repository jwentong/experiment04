# SPEC

## 用户与场景

系统面向课堂中的 8 个本地分机和 2 条模拟出局中继。本地分机 1001 至 1008 绑定链路 0 的 TS1 至 TS8，中继 T1、T2 绑定链路 1 的 TS9、TS10。用户可以通过操作台摘机、拨号、应答和挂机；外线端点通过 ANSWER/HANGUP 事件模拟应答与释放。主要场景包括本地双向通话、出局双向通话、两通并发、主叫或被叫挂机、忙线、收号超时、无人应答、振铃取消、旧定时器、网络拒绝、中继耗尽和释放后复用。系统必须使用真实 Project 状态和 T/S 控制表，不允许为某个场景硬编码结果。

## 范围与约束

本实验只实现单机、逻辑时钟和软件事件队列，不连接真实电话网，不实现 SIP、音频编解码、麦克风、云端部署或操作系统实时调度。所有时间都是非负整数毫秒，同一毫秒事件按入队顺序处理。T/S 交换采用固定先 T 后 S 的单路径，存在内部阻塞时不自动绕路。学生只修改 routing.py、resources.py、records.py、project.py，以及报告和自拟测试；runtime、switch_*、scenarios、server、grading 和工作流使用教师版本。资源占用必须通过 ResourcePool 记录，不能只依赖 hooks 判断。

## 关键决策

号码路由采用“完整本地号码优先，其次最长前缀出局路由”的顺序；本地号码和路由表都从配置读取，不写死 1001 或 9001。资源池使用“资源键→call_id”的所有权字典，申请时先检查全部键，再一次写入，失败不留下部分占用。中继按 T1、T2 顺序选择首个可用项，振铃阶段就占用中继。接续时只有在 connect_pair 成功后才进入 CONNECTED 并记录 answer_ms；失败统一清理为 NETWORK_BUSY。finish 必须幂等，第一次写话单并释放所有资源，重复调用不再写第二条话单。仍摘机的本地用户进入 waiting，必须收到真实 ONHOOK 后才恢复可用。

## 验收标准

运行 src.run_experiment 必须得到 20/20 个场景通过，并生成 scenario_results.json、call_events.jsonl、cdr.json、metrics.json 和 resource_timeline.png。50 项公开测试和至少 2 项自拟测试必须全部通过。trunk_exhaustion 的统计应为 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、duration_ms=0、reasons={'NO_TRUNK':1}。本地通话帧 0 的 TS1=3、TS2=6 必须在输出帧 1 交换为 TS1=6、TS2=3；外线 T1 的 TS9 字节 128 必须送到 1001，释放后输出为 0xD5。

