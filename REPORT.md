# REPORT

## 原理与手算

整机是一条事件流水线：Kernel按(time_ms, sequence)的字典序取出事件，逻辑时钟只在处理事件时前进，因此不需要线程或真实等待；Project.handle收到OFFHOOK先为用户建Call并申请user键、arm DIAL 5000，收到DIGIT把一位追加到digits并交给dial，dial调用resolve决定继续收号还是申请被叫/中继。号码分析先看完整本地号，再在所有“digits以prefix开头且长度等于length”的路由中取最长prefix；资源池先检查全部键再一次性写入，任一键被其他呼叫持有就整体失败。接续成功必须同时满足端点合法、双向T/S表无冲突，connect_pair才会写入两条方向；本地通话的端点分别是链路0的TS1和TS2，交换后在输出帧里互换字节，中继通话的一端换成链路1的TS9或TS10，因此同一时隙编号在不同链路上不会互相覆盖。手算一例：1001在0ms摘机，100/200/300/400ms拨9/0/0/1，前三位都是INCOMPLETE，400ms时len等于路由length且以9开头，判为TRUNK，按T1、T2顺序申请到T1并进入RINGING，800ms外线ANSWER触发answer，connect_pair写入T0[9]=1、T1[1]=9、S[(1,9)]=0、S[(0,1)]=1，话单在1200ms外线HANGUP时结束，时长=1200-800=400ms。释放后两个方向都回到0xD5=213。

## 结果分析

运行python -m src.run_experiment得到20/20，五个结果文件来自同一次真实执行。scenario_results.json逐项passed全为true；call_events.jsonl共1000余行，每条含时间、事件、呼叫、hooks、waiting、owners、T/S快照、话单和统计；cdr.json共15条话单。资源耗尽场景的metrics.json为attempts=3、answered=2、completed=1、active=2、answer_rate=0.6666666666666666、trunks_used=2、duration_ms=0，唯一结束原因是NO_TRUNK，与PRD给出的验收数值一致；释放复用场景第一条话单为C1、answer_ms=800、end_ms=1200、duration_ms=400。resource_timeline.png上两条曲线分别是资源耗尽（400ms前占用升到2）与释放复用（约400ms占用1、约1100ms回0、约1700ms再占1），是0、1、0、1四个台阶。字节证据：local_pcm输入帧0的TS1=3、TS2=6，输出帧TS1=6、TS2=3；trunk_pcm外线T1输入字节为128（101+9×3），1001收到128，外线TS9收到3；释放后TS1、TS2均为213（0xD5）。忙场景中1003拨1002得到USER_BUSY，原C1仍CONNECTED且pairs保持1条，说明拒绝新呼叫不破坏已接通话路。

## 反例与局限

自拟测试针对两个容易写错的点：一是中继全忙时不能动已接通的呼叫，构造两通出局呼叫占满T1、T2后让1003再拨9003，断言第三通reason为NO_TRUNK、前两通仍CONNECTED，并用pool.owners前后相等证明没有误删资源；二是释放必须归还全部键且只写一条话单，接通后外线挂机断言owners为空、records长度为1、duration为400，再手动重复finish一次断言records仍为1，验证幂等。另有一项字节测试断言本地应答后两个时隙互换。局限方面：本实验是单进程逻辑时钟，没有真实125μs帧调度、并发抢占或定时器抖动；用户固定为1001至1008、中继固定T1、T2，没有多级交换和自动绕路；号码分析只支持ASCII数字与简单前缀路由，没有局向变换、缩位拨号或费率；话单只有基本字段，没有计费规则、语音质量或鉴权；TDD样本只有两项功能，不能证明所有分支都先测试后实现。
