# SPEC

## 用户与场景
本实验面向“通信原理”课程学生，模拟一台8分机2中继的小型数字程控交换机。主叫分机摘机、拨号，被叫分机或模拟外线应答，建立双向话路；挂机或超时释放资源并写入话单。用户通过浏览器操作台（http://127.0.0.1:8040）或场景脚本触发事件，Project 负责号码分析与资源申请，调用T/S交换模块接通双方，话单与统计返回操作台。系统必须处理本地呼叫、出局呼叫、重复释放、等待挂机、旧定时器、并发本地、忙不破坏原呼叫、外线PCM、外线释放、中继复用、中继耗尽、非法号码、自呼、收号超时、无人应答、振铃取消、网络拒绝、重复采样和不存在路由组等20个场景。

## 范围与约束
每次操作必须调用真实Project状态，禁止硬编码场景结果。所有时间使用整数毫秒的逻辑时钟，不要求线程或实时调度。8个本地分机1001—1008分别绑定链路0的TS1—TS8；2条出局中继T1、T2绑定链路1的TS9、TS10；每条中继承载一通双向呼叫。外线为可手动应答的模拟端点，不接真实电话网，不要求麦克风、SIP或云端部署。PCM采用可核对的字节序列，输入帧k在输出帧k+1可用。只提交src/routing.py、src/resources.py、src/project.py、src/records.py四个源码文件，云端不收集额外源码文件，避免本地与云端执行不一致。

## 关键决策
采用一次性原子申请资源：ResourcePool.acquire先检查所有键空闲，再一次性写入；失败字典保持原状，避免部分占用。相同呼叫重复申请可成功（幂等），keys重复抛ValueError。路由选择优先匹配完整本地号码，其次在“前缀匹配且长度等于length”的路由中选择最长前缀；无完整匹配但仍可能形成合法号码则INCOMPLETE，否则INVALID。OUT中继组按T1、T2顺序选择首个可用中继，振铃阶段已占用；全部占用返回NO_TRUNK，不影响已有呼叫。TIMEOUT事件必须匹配call_id与token，旧token或类型不符时保持状态及资源不变。

## 验收标准
- 运行 src.run_experiment 得到 20/20，生成 results/scenario_results.json、results/call_events.jsonl、results/cdr.json、results/metrics.json、results/resource_timeline.png。
- 运行 pytest grading -q 全部通过。
- 资源耗尽场景：三位用户同时摘机，400ms前两通占用T1、T2，第三通NO_TRUNK；统计 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2，唯一结束原因NO_TRUNK。
- 释放复用场景：400ms占用T1，800ms应答，1200ms外线挂机释放，1700ms新呼叫再次占用T1，2100ms应答，占用曲线为0、1、0、1，第一条话单时长400ms。
- 本地PCM场景：TS1=3、TS2=6，交换后目的TS1=6、TS2=3；外线T1输入字节为128，1001接收128，外线TS9接收3。
