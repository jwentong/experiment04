# 实验四　小型数字程控交换机综合项目

姓名：杨欣　学号：2025280305

班级：现代交换原理-星期一致理楼L3-714

本报告记录本次由 AI 辅助完成的软件仿真实验。依据教师 PRD 与仓库 main 的 896d74990a3439f60526ee929dffe77058b7145b 版本实现；未连接真实电话网。本地验收完成后，按用户要求通过账号 SofiaRuby845 提交至 GitHub，已创建[教师仓库 PR #8](https://github.com/jwentong/experiment04/pull/8)。云端评分以该 PR 与教师 Actions 的实际运行记录为准，本报告不将本地通过结果当成云端分数。

## 原理与手算
整机采用确定性离散事件模型。事件队列以整数毫秒和入队序号排序，因此同一时刻的先后关系可以复现。主叫摘机后预留主叫资源，在 COLLECTING 状态收号；号码分析优先判断完整本地号码，再从完整出局路由中选最长前缀。成功申请被叫或中继后进入 RINGING，应答时通过 connect_pair 建立双向 T/S 映射，转入 CONNECTED；挂机或有效超时进入 ENDED，释放资源并生成唯一话单。

T 级根据目的时隙读取源时隙，S 级选择源链路。1001 对应链路0的 TS1，1002 对应链路0的 TS2。帧0的样本公式是 (101×link+3×slot+17×frame_id) mod 256，因此 TS1 为3，TS2为6；接通后目的 TS1 收到6，TS2收到3。T1 对应链路1的 TS9，样本为101+9×3=128；1001接收128，外线TS9接收3。输入帧k的交换结果在输出帧k+1可用，S级不再额外增加一帧。释放后相应输出为0xD5，即十进制213。

资源池先检查整组键的归属，只有全部可申请才一次性写入，避免失败时残留主叫或中继占用。应答时刻为800ms、结束时刻为1200ms，时长为1200−800=400ms。没有应答时刻的话单时长为0；answer_ms=0也是有效应答，必须用 is not None 判断。

## 结果分析
教师脚本 src.run_experiment 的实得结果为20/20，五份结果文件均由本次实现重新运行生成，没有复制 examples 的教师结果。trunk_exhaustion 在400ms取得两条中继，第三次申请结束为NO_TRUNK；800ms前两通接通。metrics.json记录 attempts=3、answered=2、completed=1、active=2、trunks_used=2、answer_rate=2/3、duration_ms=0。这里 completed 表示已结束呼叫数，不表示接通成功数；时长只汇总已结束话单，因此两通仍在进行时总时长仍为0。

trunk_reuse 的真实事件日志显示400ms占用T1，800ms应答，1200ms外线挂机后释放，1700ms新呼叫再次占用T1，2100ms应答。资源曲线依次为0、1、0、1，第一条话单时长400ms。说明资源保留覆盖振铃和通话阶段，而不是应答后才分配。resource_timeline.png直接从事件日志的统计字段绘制。

主叫挂机后，对端仍摘机则进入waiting，必须收到真实ONHOOK才能重新参与呼叫。结束清理不把对端hooks强行归零。旧计时器按token和timer_kind共同过滤，从而避免已接通呼叫被收号或振铃超时误清理。新增竞争测试确认失败呼叫不会抢走被叫归属，同毫秒外线应答与挂机按入队顺序分别产生NORMAL_CLEAR和CALLER_CANCEL。

## 反例与局限
若资源申请边检查边写入，遇到最后一个被占键时就会遗留前面的资源。新增原子性测试先由C1占用T1，再让C2同时申请空闲用户和T1，要求失败后字典完全不变。若路由总是先匹配出局前缀，本地号码91会误走外线；使用不同于默认配置的21、91和98前缀验证优先级，避免实现只对1001与9001有效。

接近5000ms时输入数字不能重置总收号时限；相同令牌但错误类型的TIMEOUT也必须忽略。中继全忙后的PCM测试进一步核查两通既有通话字节未受影响，释放其中一路后另一通仍可交换，释放时隙恢复0xD5。仅有图形相似或连接数量相等不足以证明业务正确。

本模型用字节模式代替真实语音，只描述有限端点和T/S映射，不包含SIP、真实PCM硬件、信令互通、实时调度或真实计费规则。已验证本地脚本、模块和HTTP接口；没有把浏览器人工操作写成已完成，云端评分以实际运行记录为准。期末可在现有状态机、资源池和可复现实验日志基础上增加端点规模、呼叫转移和持久化，扩展后仍需检查交换映射冲突与结束清理不变量。

## 证据索引
先行失败：evidence/tdd_red.txt；基础模块通过：evidence/tdd_green.txt；整机与新增边界测试：evidence/core_tests.txt；首次全量验证：evidence/final_tests.txt。场景明细、逐事件日志、话单、统计和资源图位于results/。原始 TDD 日志及 evidence/verification.json 保留为本地阶段的历史快照，其中未进行云端提交的描述仅指当时状态。文中 d531c1f、0ae7fdd、c29975b 均为本地开发提交编号，可从仓库中的开发历史.bundle复核，不是本次 Fork 分支的提交编号。

## GitHub提交记录
已提交至 [SofiaRuby845/experiment04](https://github.com/SofiaRuby845/experiment04)，分支为 submission-2025280305；教师仓库的接收分支为 main。PR 标题为“现代交换实验04-杨欣-2025280305”，地址为 https://github.com/jwentong/experiment04/pull/8 。首次 GitHub 提交为 48c681052816d769dc0dc9df4c54b6a0679b001d，后续补充沿用同一 PR 分支。云端运行状态与最终分数以 PR 和[教师 Actions](https://github.com/jwentong/experiment04/actions)为准。


## 模块关系图
![用户事件、呼叫控制、资源管理与T/S交换的关系](evidence/system_relationship.png)

Project负责业务状态转换，resolve只分析号码，ResourcePool管理归属，connect_pair建立双向T/S映射。挂机和有效超时汇入finish，清理后生成话单；snapshot汇总状态、资源与统计供操作台及结果文件读取。逐项场景证据见ACCEPTANCE.md的“逐项场景验收”。

## 已取得的云端结果
补齐班级前的报告提交 `2c59c0abb891d82df3c5ee3d97d322402167e894` 已获得教师自动评分：实验70/70、报告30/30、总分100/100，身份匹配杨欣2025280305。证据为 [教师评分运行](https://github.com/jwentong/experiment04/actions/runs/47738769900) 和 `evidence/cloud_grade_2c59c0a.json`。该分数属于注明的历史版本；本次补全后仍向PR #8推送，以最新提交对应评分确认重新上交。报告自动评分核查结构及交付完整性，不等同教师人工内容评价。
