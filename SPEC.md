# SPEC

## 用户与场景
本实验面向《现代交换原理》课程的学生与教师。使用者通过场景脚本或浏览器操作台，操作一台 8 分机（1001–1008）、2 条出局中继（T1、T2）的教学交换机：摘机、拨号、振铃、应答、挂机、超时、外线接续与释放，并查看话单与运行统计。

## 范围与约束
只做单机、单进程、整数毫秒逻辑时钟的离线仿真；不接真实电话网，不做 SIP、音频、线程或实时调度。8 个分机绑定链路 0 的 TS1–TS8，T1、T2 绑定链路 1 的 TS9、TS10，每条中继只能承载一通双向呼叫。号码分析只接受 ASCII 数字，默认路由 prefix=9、length=4、group=OUT。

## 关键决策
1) 号码分析按“完整本地号 → 完整出局号（最长前缀）→ 仍可能合法则 INCOMPLETE → 否则 INVALID”的顺序判断；2) 资源申请采用“先检查全部键、再一次性写入”的原子语义，冲突时绝不留下部分占用；3) 呼叫结束统一走 finish：断开 T/S 话路、释放资源、取消定时器、写一条话单，重复调用不重复写；4) 仍摘机的本地用户进入 waiting，只有真实 ONHOOK 才能再次使用。

## 验收标准
运行 `python -m pytest grading student_tests -q` 全部通过；`python -m src.run_experiment` 输出 20/20，生成 scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png 五个文件；本地通话帧 0 的 TS1=3、TS2=6 交换后互为 6/3；trunk_exhaustion 的统计为 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2。
