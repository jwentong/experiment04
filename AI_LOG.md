# AI_LOG

## 需求澄清

本次目标是给课程学生做一台8分机、2中继的教学交换机，必须完成号码路由、资源原子申请、接续释放、话单统计四块，并通过20个场景、自拟测试和五份过程文档验收。我先向AI说明三类用户场景（本地互拨、出局呼叫、资源竞争与异常接续）和硬约束：只改routing.py、resources.py、project.py、records.py，不改kernel、config、switch_*、scenarios和grading；时间必须是整数毫秒逻辑时钟；不能硬编码1001或9001，因为测试会改号码表和路由表。AI反问了两点并得到确认：外线应答与挂机用ANSWER、HANGUP事件按call_id关联；重复OFFHOOK不能新建第二通呼叫。

## 建议与决策

AI建议把号码分析写成“完整本地号优先、其次最长前缀、最后判断是否还能补全”的三段式，而不是自己写正则或按长度截断，我采纳并在resolve里先做ASCII校验，保证全角数字和非数字直接INVALID。资源池上AI建议先整体检查再统一写入，避免部分占用；我采纳，并保留了“同一呼叫重复申请同一键仍成功”的幂等语义。控制流上AI建议把“号码分析后的推进”单独做成dial(c)，让handle只负责分发事件，这样收号和路由不混在事件分支里；我采纳，四个函数职责因此清晰。关于仍摘机的用户，AI建议不要改hooks而是集中放进waiting集合，我采纳并在finish里只对hook为1的用户登记等待。AI最初建议在answer里先cancel再connect，我改成连接成功后才cancel，避免连接失败时定时器状态与真实话路不一致。

## 失败与修复

按TDD要求先写自拟测试再实现，第一次运行python -m pytest student_tests -q得到3 failed，报错是NotImplementedError: 请完成实验四任务，位置在src/project.py:25的handle；红的结果保存在本机tdd_red.log中，说明测试确实先于实现运行。实现后同一命令变为3 passed，保存在tdd_green.log。联调阶段还遇到两个具体问题：一是最初把TRUNK的callee也当成用户写进waiting，导致外线号码出现在等待集合里，改为只对self.hooks中存在的用户登记；二是finish重复调用会写第二条话单，增加“state已经是ENDED就直接返回”的判断后，duplicate_release场景通过。

## 验证证据

命令与结果：python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q为18 passed；python -m pytest grading/test_project.py -q为20 passed；python -m src.run_experiment输出20/20 scenarios passed并生成五个结果文件；python -m pytest grading student_tests -q全部通过；python grading/run_grading.py --local得到实验70/70、报告30/30。手算与实测一致：local_pcm的3、6变为6、3；trunk_pcm的外线字节128到达1001、外线TS9收到3；释放后213即0xD5；metrics.json为attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、reason仅NO_TRUNK。提交编号：失败用例提交f38759c，实现提交3dd9feb。
