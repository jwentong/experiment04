# AI_LOG

姓名：卢学翔　学号：2024280318

## 需求澄清

开工前我先向 AI 说明"给谁用、解决什么、必须完成什么"，并要求它先提问再动手。澄清出的关键点有四个：一是规模与绑定关系必须从 config 读，1001—1008 绑链路 0 的 TS1—TS8、T1/T2 绑链路 1 的 TS9/TS10，因此任何写死 1001 或 9001 的实现都会在额外测试里挂掉；二是"完整号码"的判定要同时看本地号码表和路由表，空串与前缀要判 INCOMPLETE 而不是 INVALID；三是资源申请必须整笔原子，只要有任意一个键被别的 call_id 占着就整笔失败；四是时间语义是整数毫秒逻辑时钟，数字输入不重置 5000ms 的收号时限。我还追问了"接不通"和"没资源"的区别，确认接不通由 connect_pair 返回 False 决定、原因码是 NETWORK_BUSY，没资源是 NO_TRUNK，两者不能混用。

## 建议与决策

AI 给出的建议里我采纳了三条：第一，把资源键统一成 user:1001 与 trunk:T1 的前缀式命名，让 release、summarize 的 trunks_used 只靠键前缀就能统计，不必再维护一份平行状态；第二，finish 用"第一次才生效"的幂等写法，先 disconnect、再 cancel、再 release，最后写话单，这样重复挂机和重复调用都不会写第二条话单；第三，超时校验用 token + timer_kind 双条件，cancel 时 token 自增，把旧定时器变成"到达即丢弃"。我也拒绝了一条：AI 曾建议在 OFFHOOK 里直接把用户 hooks 置 0 来回收等待状态，这会把对端强行改成挂机，违反"不得把对端 hooks 强行改成 0"，最终改为只维护 waiting 集合、由真实 ONHOOK 清除。另外我要求 dial 保持 stub 里的单参数签名，把号码分析放到函数内部重新调用 resolve，避免改动教师给定的调用形态。

## 失败与修复

第一次跑 student_tests 时两条自拟测试同时报 NotImplementedError（见 docs/tdd/tdd1_fail.log），定位到 project.handle 还是 stub，属于预期基线失败，不是逻辑错误。真正的修 Bug 发生在对照教师参考结果阶段：四个 JSON 里 cdr.json 与 metrics.json 一开始就一致，但 call_events.jsonl 有 19 行不同，差异字段固定是 calls[].callee——我的出局呼叫把拨打的 9001 写进了 callee，教师参考里外线呼叫的 callee 保持 None。修复方式是只设置 c.trunk、不再写 c.callee（话单的 callee 仍然取 digits，因此 cdr 不受影响），重跑后四个文件逐字段一致。第二个小修正是 ResourcePool 里我先前多加的 owner_of／free 两个未被调用的辅助方法，读代码时删掉，保持与 README 接口一致。

## 验证证据

分模块验收的命令与结果：pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q 首轮即 18 passed；pytest grading/test_project.py -q 为 20 passed；python -m src.run_experiment 输出 20/20 scenarios passed 并生成五个文件；pytest grading student_tests -q 为 46 passed（此时 6 项 report 用例因文档未写而失败，属预期）。实现完成后的完整 pytest 结果为全部通过，student_tests 的通过日志保存在 docs/tdd/tdd1_pass.log。手测证据：python -m src.server 后按 1001 摘机、拨 1002、1002 摘机、推进 1000ms、1001 挂机，接口返回 records 的 duration_ms=1000、hooks 中 1002 仍为 1、waiting=['1002']；再重置后三通出局，owners 为 user:1001+trunk:T1、user:1002+trunk:T2，第三通 NO_TRUNK，stats 中 attempts=3、answer_rate=0.666…。字节证据来自本机运行：帧 0 的 TS1=3、TS2=6，接通后 6 与 3 互换，外线 128 与 3 互换，释放后 213（0xD5）。
