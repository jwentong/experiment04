# PLAN

## 任务分解

把整机拆成五个小任务。任务一实现 routing.resolve：ASCII 数字校验、本地号完整匹配、出局号最长前缀匹配、INCOMPLETE 与 INVALID 的区分。任务二实现 ResourcePool：全有或全无的 acquire、只释放本呼叫的 release、重复键报错、同呼叫重复申请幂等。任务三实现 records：make_record 只接受 ENDED 呼叫，summarize 汇总 attempts、answered、completed、answer_rate、active、trunks_used、duration_ms、reasons。任务四实现 Project：handle 分派六种事件，dial 判号并申请被叫或中继，answer 调用 connect_pair 建话路，finish 释放并写话单。任务五联调：跑 20 个场景、生成五个结果文件、补自拟测试和五份文档。

## 先后依赖

路由和资源是其余两部分的前置：Project 的 dial 依赖 resolve 的返回值，finish 依赖 pool.release，所以先做任务一二并用 grading/test_routing.py、grading/test_resources.py 验证。records 依赖 Call 的字段定义，但可以独立于 Project 完成，放在第三步并用 grading/test_records.py 验证。Project 依赖前三者，是集成点，放在第四步。任务五必须在实现稳定后进行，因为结果文件由本人实现生成，实现一改就要重新跑 run_experiment，否则 cdr.json 与 call_events.jsonl 会和实跑结果不一致。

## 阶段验收

第一阶段验收路由：本地号返回 LOCAL 或 SELF_CALL 并带 target，出局号返回 TRUNK 并带 OUT 组，前三位数字返回 INCOMPLETE，非法字符和过长号码返回 INVALID。第二阶段验收资源：6 项测试全过，重点是原子性与重复释放返回 0。第三阶段验收话单：未应答 duration_ms 为 0，0ms 应答也算接通，零尝试时 answer_rate 为 0。第四阶段验收整机：project 的 20 项场景测试全过。第五阶段验收交付：run_experiment 输出 20/20，五份文档齐备，`pytest grading student_tests` 全部通过。
