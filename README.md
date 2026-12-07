# 实验四 小型数字程控交换机综合项目

使用规范化Vibe Coding完成8分机、2中继的教学交换机。将实验二的T/S交换、实验三的呼叫控制扩展为能够交互操作、运行并发场景、输出话单与统计的完整项目。建议课堂120分钟启动，课后6—8小时完成。实验70分，报告30分。

[全班成绩表](https://github.com/jwentong/experiment04/issues/1)也显示在教师仓库Actions评分运行的Summary中。**当前自动评分流程会在公开PR标题、PR评论、Issue和Actions Summary中关联或显示姓名、完整学号及分项成绩。**教师部署前必须确认已取得公开展示所需授权；未经授权，不得使用公开成绩表，应先改为受限访问的成绩发布流程，并避免在公开PR标题中填写姓名和完整学号。

教学材料：[Word实验PRD](materials/实验四_PRD_小型数字程控交换机综合项目.docx)、[教师讲解PPT](materials/实验四_小型数字程控交换机综合项目_教师讲授版.pptx)、[Word报告模板](materials/实验四_学生实验报告模板.docx)。

## 1 实验目标与边界

建立用户事件、号码路由、资源占用、交换话路、话单统计之间的完整数据流。每次操作必须调用真实Project状态，禁止硬编码场景结果。所有时间使用整数毫秒的逻辑时钟，不要求线程或实时调度。

8个本地分机1001—1008分别绑定链路0的TS1—TS8。2条出局中继T1、T2绑定链路1的TS9、TS10。每条中继承载一通双向呼叫。外线是可手动应答的模拟端点，不接真实电话网，不要求麦克风、SIP或云端部署。PCM采用可核对的字节序列，输入帧k在输出帧k+1可用。

中继选择TS9、TS10是为了与本地时隙错开，使基础T/S模型能够容纳多通独立通话。不同链路仍须检查T映射和S映射冲突，不能只看用户是否空闲。

期末项目可以在此基础上增加业务、界面和规模，本次先完成稳定的接续、资源回收、运行记录与验证闭环。

## 2 系统结构与任务

浏览器操作台或场景脚本产生事件，经Project进行号码分析与资源申请，调用T/S交换模块接通双方。挂机和超时触发清理并生成话单，状态与统计返回操作台。

|文件|学生实现|分值归属|
|---|---|---|
|src/routing.py|resolve：号码分析和最长前缀路由|10|
|src/resources.py|ResourcePool.acquire、release：资源归属与原子申请|15|
|src/project.py|Project.handle、dial、answer、finish：整机业务|20|
|src/records.py|make_record、summarize：话单与运行统计|10|
|results/|20场景、真实日志、话单、统计、资源图|10|
|student_tests/|至少2个自拟测试|5|

提供kernel.py、config.py、switch_*.py、scenarios.py、server.py和操作台。学生可以在本地改进界面，但云端功能评分使用教师版本的这些文件。提交上表四个源码文件，可在其内部拆分辅助函数；云端不收集额外源码文件，避免本地与云端执行不一致。

首次运行会遇到NotImplementedError，这是待完成任务。框架可启动不代表实验完成。教师完整实现不放入公开仓库，examples下只有参考运行结果。

## 3 号码与资源接口

resolve(digits,caller,users,routes)返回字典。kind为INCOMPLETE、INVALID、SELF_CALL、LOCAL或TRUNK。LOCAL和SELF_CALL带target；TRUNK带target和group。空串或合法前缀继续收号，仅接受ASCII数字。优先匹配完整本地号码，其次在“前缀匹配且长度等于length”的路由中选择最长前缀，无完整匹配但仍可能形成合法号码则INCOMPLETE，否则INVALID。

默认路由为prefix=9、length=4、group=OUT，例如9001。路由相同前缀与长度不得重复配置。额外测试会修改号码表和路由表，不能写死1001或9001。只有OUT中继组存在，其他组完成号码分析后结束为NO_ROUTE。

ResourcePool.owners为“资源键→call_id”字典。用户键为user:1001，中继键为trunk:T1。acquire(call_id,keys)先检查所有键，再一次性写入；其他呼叫占用任一键时返回False，整个字典保持原状。相同呼叫重复申请可成功；keys重复抛ValueError。release(call_id)只删除本呼叫资源，返回删除数量；重复释放返回0。

主叫摘机即占用自己的用户资源。完整本地号需检查被叫挂机、不在WAIT_ONHOOK且资源可申请。出局按T1、T2顺序选择首个可用中继，振铃阶段已占用。全部占用返回NO_TRUNK，不影响已有呼叫。

## 4 呼叫控制与话单

Kernel提供Call、enqueue、run、arm、cancel和snapshot。Call包含call_id、caller、start_ms、digits、callee、state、token、timer_kind、answer_ms、end_ms、reason、trunk。Project继承Kernel实现业务。状态为COLLECTING、RINGING、CONNECTED、ENDED。

|条件|必须执行的动作|
|---|---|
|空闲分机OFFHOOK|生成唯一C编号、预留主叫、开始收号，arm DIAL 5000|
|主叫在COLLECTING收到DIGIT|追加一位，调用resolve；无关用户数字忽略|
|完整合法号码|申请被叫或中继，取消收号计时，进入RINGING，arm RING 10000|
|本地被叫OFFHOOK或外线ANSWER|connect_pair成功后进入CONNECTED并记录answer_ms；失败NETWORK_BUSY并清理|
|ONHOOK或外线HANGUP|已接通NORMAL_CLEAR，否则CALLER_CANCEL；释放双向话路和所有归属|
|有效TIMEOUT|COLLECTING结束DIAL_TIMEOUT；RINGING结束NO_ANSWER|
|旧token或类型不符TIMEOUT|保持状态及资源不变|
|重复OFFHOOK/ONHOOK、已结束呼叫|不得重复创建、接续或写话单|

同一毫秒的事件（包括自动排入队列的TIMEOUT）按实际入队顺序处理，不另设TIMEOUT优先级。恰在截止时刻的用户事件若先入队则先处理，若TIMEOUT先入队则先超时；例如，已在arm计时器前排入的同刻事件先于该TIMEOUT。DIAL为从摘机起5000ms的总收号时限，数字输入不重置。RING从开始振铃起10000ms。ANSWER、HANGUP、TIMEOUT通过call_id关联，ANSWER和HANGUP仅对外线生效。本地应答用被叫OFFHOOK。

finish必须可重复调用：第一次断开话路、释放归属、取消计时、标记ENDED并写一条话单；之后不再修改。仍摘机的本地用户进入waiting，只有真实ONHOOK后才能再次使用。不得把对端hooks强行改成0。

make_record仅接受ENDED呼叫，否则ValueError。字段为call_id、caller、callee（拨打的digits）、start_ms、answer_ms、end_ms、duration_ms、reason、trunk。未应答时answer_ms为null，duration_ms=0；应答时长=end_ms-answer_ms，0ms应答也有效。summarize对Project中的全部呼叫尝试统计：attempts为呼叫数；answered为answer_ms非null的呼叫数（包括answer_ms=0）；completed为state=ENDED的呼叫数；active为尚未ENDED的呼叫数；answer_rate=answered/attempts，零尝试时为0；trunks_used为当前owners中已占用的中继资源数（用于表示实时占用，不累计历史使用）；duration_ms为已结束话单duration_ms之和；reasons为已结束呼叫按reason分组的数量。

## 5 规范化Vibe Coding操作

方法参考《规范化 Vibe Coding 方法论——OPC-AI培训营模块三-v2》的Vibe、Spec、Harness及SDD、TDD部分。

1. 阅读本规范，对AI说明“给谁用、解决什么、必须完成什么”，先让AI提问和澄清需求。
2. 复制SPEC_TEMPLATE.md为SPEC.md，写清场景、范围约束、关键决策和可检查的验收条件。教师PRD规定必做功能，学生SPEC说明自己如何实现。
3. 复制PLAN_TEMPLATE.md为PLAN.md，把工作分为路由、资源、接续、统计、联调等小任务，明确依赖和每步验收。先提交规格和计划。
4. 对至少两项功能采用TDD。例如先写“中继全忙时不得破坏已接通呼叫”的测试，运行并保存真实失败信息，完成实现后重跑保存成功信息。
5. 每次让AI只完成一个明确任务，阅读改动，运行相关测试，再提交代码。提示词说明输入、输出、允许改动文件、异常条件和验收命令。
6. 将重要建议、采纳或拒绝理由、问题定位记录到AI_LOG.md。不要上传API密钥或账号口令。
7. 在ACCEPTANCE.md逐项写预期、实际、证据路径与结论，记录两项TDD的失败、通过、命令和提交编号。失败项必须如实保留。

分支用于隔离功能开发。Worktree与子代理可用于进阶协作，不要求安装指定插件或付费工具。使用时须明确任务边界和合并后的整体测试。禁止事后编造失败记录或伪造开发时间顺序。

推荐提示词：“请先阅读README.md、SPEC.md和PLAN.md。当前只实现ResourcePool。先编写验证部分申请失败不会遗留占用的测试，展示失败原因，再实现并重跑。不要修改grading或把预期结果写死。”

## 6 本地运行与操作台

Fork https://github.com/jwentong/experiment04 后执行，将YOUR_USERNAME替换为本人GitHub用户名：

```powershell
git clone https://github.com/YOUR_USERNAME/experiment04.git
cd experiment04
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

首次将五份*_TEMPLATE.md分别复制为SPEC.md、PLAN.md、REPORT.md、AI_LOG.md、ACCEPTANCE.md。不要覆盖已写内容。完成模块后执行：

```powershell
.\.venv\Scripts\python.exe -m pytest grading/test_routing.py grading/test_resources.py -q
.\.venv\Scripts\python.exe -m src.run_experiment
.\.venv\Scripts\python.exe -m pytest grading student_tests -q
.\.venv\Scripts\python.exe -m src.server
```

浏览器访问http://127.0.0.1:8040。选1001摘机、输入1002拨号，再选1002点“摘机/应答”，应出现CONNECTED。推进1秒，再选1001挂机，话单duration_ms应为1000。1002仍需挂机。

出局示例：1001摘机拨9001，在对应呼叫行点击“模拟外线应答”。建立两通出局呼叫后，第三通应得到NO_TRUNK；释放一通后另一分机可重新使用中继。界面拨号在当前逻辑时间连续发数字，时序场景脚本则每100ms一位，二者日志时间可以不同。

## 7 预期结果与验收场景

运行src.run_experiment应得到20/20，生成以下5个文件。文件必须来自本人实现，云端会重跑并对照JSON及日志。

|文件|内容|
|---|---|
|results/scenario_results.json|20个场景逐项passed与总数|
|results/call_events.jsonl|逐事件时间、用户状态、呼叫、资源、T/S表和统计|
|results/cdr.json|各场景结束话单，scenario与call_id共同定位|
|results/metrics.json|trunk_exhaustion场景的统计|
|results/resource_timeline.png|中继耗尽与释放复用的资源阶梯图|

以下为必须保持的JSON结构约定；示例中的省略号仅表示其他场景或快照记录，不是文件中的字面内容。

`scenario_results.json`中每个场景一项；`passed`为布尔值，汇总数为整数：

```json
{
  "scenarios": [{"name": "local_pcm", "passed": true}],
  "passed": 20,
  "total": 20
}
```

`cdr.json`是数组；每项包含`scenario`及make_record定义的全部字段：

```json
[
  {
    "scenario": "local_release",
    "call_id": "C1",
    "caller": "1001",
    "callee": "1002",
    "start_ms": 0,
    "answer_ms": 800,
    "end_ms": 1200,
    "duration_ms": 400,
    "reason": "NORMAL_CLEAR",
    "trunk": null
  }
]
```

`metrics.json`是一个summarize统计对象，必须包含`attempts`、`answered`、`completed`、`answer_rate`、`active`、`trunks_used`、`duration_ms`、`reasons`。`call_events.jsonl`每行是一个独立JSON对象，包含`scenario`和Project日志快照字段：`time_ms`、`event`、`calls`、`hooks`、`waiting`、`owners`、`tables`、`records`、`stats`。文件编码为UTF-8；时间和计数使用整数，未应答的`answer_ms`及不存在的`trunk`使用JSON `null`，不得将其写成字符串。

资源耗尽图：三位用户同时摘机，400ms前两通占用T1、T2，第三通NO_TRUNK；800ms前两通应答，中继占用保持2。统计应为attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2，唯一结束原因NO_TRUNK。当前已结束话单总时长为0，因为两通成功呼叫仍在进行。

释放复用图：400ms占用T1，800ms应答，1200ms外线挂机释放，1700ms新呼叫再次占用T1，2100ms应答，占用曲线为0、1、0、1。第一条话单时长为400ms。

正常本地通话帧0：TS1=3、TS2=6，交换后目的TS1=6、TS2=3。外线T1输入字节为101+9×3=128，1001接收128，外线TS9接收3。释放后对应输出为空闲码0xD5。

20场景覆盖本地PCM、主叫挂机、被叫挂机、重复释放、等待挂机、旧定时器、并发本地、忙不破坏原呼叫、外线PCM、外线释放、中继复用、中继耗尽、非法号码、自呼、收号超时、无人应答、振铃取消、网络拒绝、重复采样和不存在路由组。

自拟测试至少2项，选择不同资源竞争或事件先后组合，写清要发现的具体错误。图形相似不代表实现正确，须核查字节、话单和资源归属。

## 8 提交与成绩查看

完成后运行全部测试，填写五份过程文档，并提交本人代码和结果：

```powershell
git add src/routing.py src/resources.py src/records.py src/project.py
git add SPEC.md PLAN.md REPORT.md AI_LOG.md ACCEPTANCE.md student_tests/
git add -f results/scenario_results.json results/call_events.jsonl
git add -f results/cdr.json results/metrics.json results/resource_timeline.png
git commit -m "完成实验四整机联调与验收"
git push origin main
```

若使用功能分支，将main替换为实际分支名。打开Fork的Contribute / Open pull request，base选择jwentong/experiment04的main，head选择自己的工作分支。

当前自动评分脚本通过PR标题“现代交换实验04-本人姓名-完整学号”匹配班级名单；姓名和学号必须与名单一致。该标题会公开个人信息，只有在获得相应授权且教师确认公开发布符合学校隐私要求时才可使用。未经授权时不要创建包含姓名和完整学号的公开PR；教师须先配置受限访问及不暴露身份信息的匹配、发布流程。仅Push到Fork不会触发教师仓库评分；在允许公开身份信息的配置下，创建PR后向同一PR分支Push即可自动重评，不要重复创建PR。

在教师仓库点击Actions，打开“实验四自动评分”的运行记录，再看Summary下的全班成绩表。也可查看PR机器人评论、Issue #1实时表以及class-gradebook附件中的HTML/CSV。未提交者也保留一行；空白分数不等于0分。Actions绿色表示评分流程运行成功，不表示满分。

自动评分不要求教师逐次批准学生代码执行。学生代码在无网络、无教师凭据的容器中执行；独立发布作业读取可信名单并汇总成绩。新PR、补交或修改标题均触发；标题不匹配时先修正再查看关联结果。

## 9 评分与报告要求

实验70分按各组测试通过比例计分，组内用例等权。报告30分分为以下6项，每项5分。

|文档|章节与最低要求|
|---|---|
|SPEC.md|用户与场景、范围与约束、关键决策、验收标准，各去空白至少40字|
|PLAN.md|任务分解、先后依赖、阶段验收，各去空白至少40字|
|REPORT.md原理|原理与手算，去空白至少100字|
|REPORT.md分析|结果分析、反例与局限，各去空白至少80字|
|AI_LOG.md|需求澄清、建议与决策、失败与修复、验证证据，各至少40字，含pytest命令|
|ACCEPTANCE.md|验收对照、TDD记录一、TDD记录二，各至少60字，含预期、实际、失败、通过、命令、提交字段|

章节使用二级标题“## 章节名”，删除TODO、待填写、请填写等占位提示。Word报告可同时提交，但自动评分读取上述Markdown文档，必须同步。报告分只检查结构和证据字段完整性，不自动评价解释质量，也不能证明TDD过程真实发生。

课堂建议：前20分钟理解整机模型，20—40分钟完成规格与计划，40—70分钟路由和资源，70—100分钟接续与话单，100—120分钟运行一条完整呼叫并提交阶段成果。课后完成全部并发与异常测试、交互演示和报告。
