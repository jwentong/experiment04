# AI_LOG

## 需求澄清

先读 PRD 与 kernel.py，明确三件事：事件全部由 Kernel 的优先队列驱动、Call 的状态只有 COLLECTING 到 ENDED 四种、超时事件通过 token 与 call_id 关联。

把两条容易误解的规则单独拿出来确认：收号时限是从摘机起算的 5000ms 且输数字不重置；中继在振铃阶段就已经占用，而不是等应答才占。这两条直接决定并发场景的结果，先问清楚再动手。

## 建议与决策

建议一：资源池先检查全部键再一次性写入，采纳。理由是部分键被占用时若先写后查，会留下归属残留，属于原子性问题。

建议二：把仍可能成形的判断由路由前缀是否以输入开头，改成输入是否以路由前缀开头，采纳。否则输入 90 会被误判为 INVALID，而它其实还能继续收成 9001。

建议三：在结束呼叫时把对端 hooks 强行改成 0，拒绝。PRD 明确禁止，改为只把仍摘机的本地用户放进 waiting 集合，等真实 ONHOOK 后再恢复可用。

## 失败与修复

第一次运行 pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q，结果 3 failed：test_prefix 把 90 判成了 INVALID；test_zero_stats 与 test_stats_denominator 报 TypeError，原因是 summarize 的参数顺序与 Kernel.snapshot 的调用方式不一致。

按 kernel.snapshot 的真实调用把 summarize 改成 calls、records、owners 三个参数，并修正前缀判断方向后，重跑得到 18 passed。

第二次运行 pytest grading/test_project.py -q，结果 20 failed，全部是 KeyError: 'C1'。原因是呼叫编号生成成了 C0001，而场景按 C1 定位。改为 C%d，并修正数字事件按分机号关联呼叫后，重跑得到 20 passed。

## 验证证据

pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q 输出 18 passed。

pytest grading/test_project.py -q 输出 20 passed。

pytest grading/test_integration.py -q 输出 5 passed。

python -m src.run_experiment 输出 20/20 scenarios passed，results 下五个文件齐全。pytest grading student_tests -q 在补齐五份文档前只剩 test_report 的六项失败。
