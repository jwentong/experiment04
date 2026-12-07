# SPEC

## 用户与场景

本系统面向现代交换原理课程的本科生，用一台教学交换机演示从摘机到话单的完整数据流。使用者是8台本地分机1001至1008，以及2条模拟出局中继T1、T2；外线不接真实电话网，由操作台手动应答或挂机。典型场景有四类：本地互拨（1001拨1002，被叫摘机应答后双向通话，任一方挂机结束并写话单）；出局呼叫（1001拨9001，占用T1，模拟外线应答后接通，外线挂机后释放并允许别的分机复用T1）；资源竞争（三通出局同时拨号，前两通占满T1、T2，第三通得到NO_TRUNK且不影响已接通的两通）；异常接续（非法号码、自呼、收号超时、无人应答、振铃取消、交换网络拒绝、重复采样、路由组不存在）。每个场景都通过Project状态机真实执行，操作台只负责投递事件和显示快照。

## 范围与约束

范围限定在单机、单进程、离线：所有时间使用整数毫秒的逻辑时钟，由事件队列按(time_ms, sequence)串行推进，不使用线程、sleep或真实定时器；交换使用实验二的T/S模型，PCM为可核对的字节序列，输入帧k在输出帧k+1可用；不实现SIP、信令编码、真实音频、数据库或云端部署。每个本地用户固定占用链路0的TS1至TS8，中继固定占用链路1的TS9、TS10，每条中继同时只能承载一通双向呼叫。资源以字符串键登记（user:1001、trunk:T1），由ResourcePool统一原子申请与释放。可改动的代码只有routing.py、resources.py、project.py、records.py四个文件，kernel.py、config.py、switch_*.py、scenarios.py、server.py和grading保持教师版本，云端评分也只收集这四个源码文件。

## 关键决策

第一，号码分析采用“完整本地号优先、其次最长前缀路由”的顺序：先看digits是否命中本地用户表，再在所有“digits以prefix开头且长度等于length”的路由中取最长prefix，剩余情况只要能继续补成合法号码就返回INCOMPLETE，否则INVALID；只接受ASCII数字，避免全角数字被误判。第二，资源申请使用“先整体检查、后一次性写入”的原子策略，任一键被其他呼叫占用就返回False且不留下部分占用；同一呼叫重复申请相同键视为成功，释放只删除本呼叫拥有的键。第三，呼叫控制把“仍摘机但呼叫已结束”的用户放进waiting集合，不修改hooks，只有真实ONHOOK事件才能解除等待，防止把对端状态强行改写。第四，finish设计为幂等：只有第一次调用会断话路、释放归属、取消计时、写一条话单，之后直接返回，从而同时满足重复释放与重复ONHOOK两种场景。

## 验收标准

验收以可执行证据为准：运行python -m pytest grading/test_routing.py grading/test_resources.py -q必须全部通过；运行python -m src.run_experiment必须输出20/20并生成results/scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png五个文件；运行python -m pytest grading student_tests -q必须全部通过；手动检查三处字节：本地通话接通后输出链路0的TS1、TS2应为输入的6、3，外线通话中链路0的TS1应为128（外线T1字节）、链路1的TS9应为3，释放后两个方向都回到0xD5；中继耗尽场景的统计必须为attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、唯一结束原因NO_TRUNK；释放复用场景的中继占用曲线必须是0、1、0、1且第一条话单时长为400ms。
