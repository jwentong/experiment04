# 实验四：小型数字程控交换机综合项目实验报告

## 实验信息
实验仓库在当前工具中映射为E:/Prd/test4/experiment04。依据2026年12月5日版Word任务书及仓库学生报告模板完成。运行日期以证据日志为准，本机记录为2026年12月7日、UTC+08:00。姓名、完整学号、班级和GitHub用户名未提供，未代填身份。所有改动保持本地未暂存、未提交；没有push、PR或云端成绩，后续由本人操作。Word报告和全部证据副本输出至E:/Prd/test4/新建文件夹。

## 规格与开发计划
系统面向现代交换原理课程学习者，用操作台和可重放场景观察用户事件如何经过号码分析、资源归属、呼叫状态机和T/S交换表形成双向话路。范围为8个分机、2条模拟中继，毫秒逻辑时钟与确定性PCM字节，不接真实电话网络。规格和计划在实现之前形成，分别见SPEC.md和PLAN.md。

实现顺序为资源、路由、话单、整机、场景导出、操作台及报告。只修改四个规定源码，教师Kernel、交换网络、场景和评分脚本均保持原样。第一项TDD检验原子申请和归属隔离；第二项TDD检验中继全忙后原通话与PCM仍可使用。按照用户要求，本次用日志记录阶段验收，不执行任务书中的阶段提交，提交编号统一如实记为未提交。

## 原理与手算
用户事件从浏览器或场景脚本进入Kernel事件队列，按整数毫秒和入队序号排序，再由Project.handle根据事件种类及当前状态处理。主叫摘机生成唯一C编号并占用user资源，进入COLLECTING；resolve对逐位号码做本地优先、最长前缀路由分析。完整号码申请被叫或中继后进入RINGING；应答时connect_pair建立两个方向的T表与S表，成功后进入CONNECTED。挂机或有效超时调用finish，断开交换表、释放归属、取消定时并写一条话单。结束状态不可再次修改。

数据关系：用户事件 → Kernel队列与逻辑时钟 → Project呼叫控制 → resolve号码分析 → ResourcePool资源归属 → connect_pair双向T/S交换表 → PCM帧交换；挂机或超时返回finish → CDR话单 → summarize统计 → 操作台及results。资源表决定业务归属，交换表决定字节通路，两类检查均不可省略。

T交换在输入链路上把源时隙数据移动至目标时隙，S交换再选择输入链路到目标输出链路，控制表均以输出指向输入。1001与1002通话时，T[0]为{2:1,1:2}，S为{(0,2):0,(0,1):0}。帧0的输入TS1=3、TS2=6，输出TS1=6、TS2=3。

1001与T1通话时，1001端口为(0,1)，T1为(1,9)。正向T[0][9]=1、S[(1,9)]=0，反向T[1][1]=9、S[(0,1)]=1。样本公式为(link×101+slot×3+frame_id×17) mod 256，因此帧0的1001输入为3，T1输入为101+9×3=128；1001输出接收128，T1输出接收3。输入帧k的结果在输出帧k+1可用，S单元不再追加帧。释放后两个端口输出都为0xD5，即十进制213。

资源原子申请先检查所有键，不允许先写入部分空闲键再遇到冲突而遗留占用。相同call_id重复申请允许成功，重复资源键报ValueError，release只删除该呼叫的键。finish在释放前收集当前呼叫实际拥有的本地用户，只有这些用户仍摘机才进入waiting；忙碌被叫属于其他呼叫，不能被此次失败误标。等待用户只有真实ONHOOK后才能再次使用。

DIAL计时从摘机开始固定5000ms，逐位输入不延期；完整号码开始RING计时10000ms。arm和cancel递增token，超时必须同时满足call_id、token、类型及状态，旧超时不得释放已接通话路。800ms应答、1200ms结束的duration_ms=1200−800=400ms；应答在0ms同样有效，不能用真值判断丢掉该应答。

## 运行结果
规定场景20/20通过，证据为evidence/scenarios_final.log和results/scenario_results.json。全部JSON、JSONL与图片均由当前实现执行src.run_experiment生成，没有从examples复制结果。五个结果文件为scenario_results.json、call_events.jsonl、cdr.json、metrics.json和resource_timeline.png，位于results目录。

最终公开与自拟测试合计63 passed，见evidence/final_pytest.log。本地公开评分器输出实验70/70、报告30/30、合计100/100，见.grade/grade_report.json及evidence/local_grading.log；该结果是本地规则检查，不是教师远端评分。

| 验收项目 | 实际结果 | 证据 |
|---|---|---|
| 路由与资源基础 | 12项通过 | evidence/number_resources_final.log |
| 中继耗尽 | attempts=3，answered=2，completed=1，active=2，trunks_used=2 | results/metrics.json |
| 接通率与原因 | answer_rate=2/3，reasons={NO_TRUNK:1}，结束话单总时长0 | results/metrics.json |
| 释放复用 | T1在400ms占用、1200ms释放、1700ms再占用；第一条话单400ms | results/call_events.jsonl、results/cdr.json |
| PCM与帧延迟 | 本地6/3、外线128/3、释放后213，输入帧0在输出帧1可用 | student_tests/test_project_edges.py、evidence/project_edges_green.log |
| 真实浏览器本地流程 | CONNECTED，推进1秒后话单1000ms，对端1002保持摘机并等待挂机 | evidence/console_local_connected.png、evidence/console_local_cdr.png |
| 真实浏览器外线流程 | 第三通NO_TRUNK，前两通CONNECTED；释放后C4复用T1，T2仍属于C2 | evidence/console_trunk_exhaustion.png、evidence/console_trunk_reuse.png |
| 浏览器脚本错误 | 0项pageerror，关键HTTP请求返回200 | evidence/console_verification.json、evidence/console_server.log |

![中继耗尽与释放复用的资源阶梯图](results/resource_timeline.png)

![本地通话结束1000ms及对端等待挂机](evidence/console_local_cdr.png)

## 结果分析
中继耗尽场景有三次摘机尝试，前两通在400ms完成收号并占用T1、T2，第三通因中继资源不足结束为NO_TRUNK，但不会破坏原资源和交换表。800ms前两通应答后，占用仍为2，answered变为2，active为2，而completed仅为1，接通率的分母必须包含失败的第三次尝试，所以为2/3。此时duration_ms为0不是成功呼叫没有通话，而是两通成功呼叫仍活动，统计仅累加已经结束的话单时长。

资源图上方为耗尽场景，下方为释放复用场景。下方T1占用序列为0→1→0→1，对应400ms收齐号码、800ms应答但占用不变、1200ms外线挂机释放、1700ms新呼叫再次申请，2100ms应答仍占用。首通从800ms至1200ms产生400ms话单。浏览器在同一逻辑时间连续发出数字，因而浏览器日志与每100ms输入一位的场景脚本时间不同；这不影响相同状态转换和归属规则。

## TDD与反例验证
TDD一先编写student_tests/test_resources_atomic.py并运行，2项真实失败于ResourcePool.acquire的NotImplementedError；实现全部键检查、一次性写入和按归属释放后，与教师资源测试合计8项通过。原始失败evidence/tdd01_resources_red.log、通过evidence/tdd01_resources_green.log均保留，具体命令见ACCEPTANCE.md。该反例把空闲用户键放在已占用中继前后，能识别错误的部分申请；另一个反例用一次性迭代器重复键检查校验时机。

TDD二在资源、路由与话单已通过后编写student_tests/test_project_contention.py，首次运行真实失败于Project.handle的NotImplementedError。实现状态机后，自拟案例加20项教师整机测试合计21项通过，日志为evidence/tdd02_project_red.log与evidence/tdd02_project_green.log。反例先接通两条外线，再让第三通竞争，严格核对前两通资源、交换表和双向PCM，随后释放T1验证另一分机复用而T2保持归属。

另外补充忙碌失败、同毫秒应答与挂机先后、收号总时限、错误类型超时、本地呼叫忽略外线事件、等待真实挂机、帧延迟与空闲码等反例。忙碌失败反例真实发现waiting额外包含原通话被叫1002，失败日志evidence/busy_waiting_red.log；修复后整机边界相关29项通过，见evidence/project_edges_green.log。没有删除失败项或把早期未实现错误表述为业务断言错误。提交：未提交，由本人后续操作，不存在本次开发提交编号。

## AI协作与验收
需求来源是用户指定的原始Word任务书，重点落实第五部分的规格先行、逐项实现、真实TDD与AI记录，以及第六部分的虚拟环境、生成结果和浏览器运行。已向用户询问报告身份信息，未提供的信息如实记录。各阶段按PLAN明确输入、输出、允许修改的单一模块和验收命令；记录和决策详见AI_LOG.md，逐项预期与实际详见ACCEPTANCE.md。真实Edge无头浏览器操作原网页，服务绑定127.0.0.1:8040，验证结束后已关闭本次验证启动的服务。

## 反例与局限
资源可用不保证T/S网络一定可接通，教师network_failure场景通过预占T表验证NETWORK_BUSY及清理行为；这说明只检查用户空闲会漏掉网络冲突。中继耗尽与忙碌反例进一步说明失败呼叫只能清理自身归属，既不能断开已有通话，也不能把其他通话用户加入waiting。过期token、错误类型超时和同毫秒先后测试用于排除异步事件造成的误释放或重复话单。

该系统是单线程逻辑时钟的教学模型，PCM为确定性字节，不支持真实音频、SIP、电话网、线程安全调度、重启恢复或长期话单存储；两条模拟中继的容量固定。浏览器测试使用实际Edge页面自动操作，不能代表全部人工体验或跨浏览器兼容性。公开测试和本地评分仅覆盖可执行规则及文档结构，不代表教师对解释质量的评价，也不代表云端成绩。身份信息和提交、PR、教师Actions由本人后续补充完成。

## 复现命令
在仓库根目录运行以下PowerShell命令，复现时不得覆盖已有的原始失败日志：

```powershell
.\.venv\Scripts\python.exe -m pytest grading/test_routing.py grading/test_resources.py -q
.\.venv\Scripts\python.exe -m src.run_experiment
.\.venv\Scripts\python.exe -m pytest grading student_tests -q
.\.venv\Scripts\python.exe student_tests/verify_console.py
.\.venv\Scripts\python.exe -m src.server
```

最后一条启动操作台，浏览器访问http://127.0.0.1:8040；按Ctrl+C停止。最终全套测试与本地公开评分日志分别见evidence/final_pytest.log、evidence/local_grading.log，评分JSON位于.grade/grade_report.json；它们不涉及任何远端提交。
