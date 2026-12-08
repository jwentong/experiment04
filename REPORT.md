# REPORT

## 原理与手算
T/S交换：输入帧k的结果在输出帧k+1可用。1001占link0 TS1、1002占link0 TS2。T单元把输入TS1搬到输出TS2、输入TS2搬到输出TS1，S单元在本链路内保持原链路，于是形成双向通路。样例帧字节为link×101+slot×3：TS1=3、TS2=6，交换后目的TS1=6、目的TS2=3。外线T1在link1 TS9，输入字节101+9×3=128，交换后1001收到128、外线TS9收到3。释放时删除t_maps与s_map对应项，输出恢复空闲码0xD5。
计费手算：800ms应答、1200ms挂机，时长=1200−800=400ms。DIAL从摘机起算5000ms、数字不重置，故dial_timeout在5000ms结束；RING从振铃起算10000ms，no_answer在400+10000=10400ms结束，未应答时duration记为0。
统计手算：3次尝试中2次应答，answer_rate=2/3≈0.667；T1、T2均被占，trunks_used=2；只有C3因NO_TRUNK结束，故completed=1、active=2、duration_ms=0。

## 结果分析
run_experiment输出20/20，metrics.json与规范给出的期望值逐字段一致。resource_timeline上图在400ms由0跳到2并保持到800ms，下图为0→1（400ms）、回0（1200ms）、再1（1700ms），与中继复用叙述吻合。cdr.json共15条：trunk_reuse的C1时长为400ms且trunk为T1，说明T1被释放后可复用；trunk_exhaustion只有C3一条NO_TRUNK话单且时长为0，说明未应答不计费。集成测试同时校验了JSON与日志逐行一致，因此结果文件可由实现重跑得到。

## 反例与局限
反例一：若中继选择只看用户是否空闲，busy_preserves场景的第三通会抢走已占用的T映射，已通呼叫变为静音；本实现用ResourcePool的键判定，失败时整体不写入，已通呼叫的t_maps与owners保持不变。反例二：若每收一位就重置DIAL计时，dial_timeout永远不到期；本实现只在摘机时arm一次。局限是模型为单进程逻辑时钟，不含真实调度抖动，也没有SIP信令与语音通路；waiting只是本地状态，无法反映真实话机长时间不挂机的监管释放。
