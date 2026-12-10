# AI_LOG

## 需求澄清

开始前先让 AI 只读不改：说明实验四是把实验三的呼叫控制扩展成 8 分机加 2 中继的整机，要求实现 routing、resources、project、records 四个文件，结果文件必须由本人实现实跑生成，不能硬编码。追问了三件事：一是哪些文件允许改，确认 kernel、config、switch_*、scenarios、server 和 grading 都不能动；二是号码分析与资源归属的接口细节，确认 resolve 返回 kind 与 target、group，资源键是 user:1001 与 trunk:T1；三是 20 个场景的判定条件，确认它们都写在 teacher 的 scenarios.py 里，学生只需让实现满足这些断言，不能改场景。

## 建议与决策

AI 建议资源申请必须“先全查再一次性写入”，而不是边查边写，这样任一键冲突时 owners 保持原状；采纳，并在 acquire 里先 set 去重再遍历。AI 建议定时器沿用实验三的代次 token 方案，arm 和 cancel 都让 token 加一，超时事件先比对 call_id、token、timer_kind 再判状态；采纳，stale_timer 与 no_answer 两个场景因此同时成立。AI 建议中继在振铃阶段就占用，而不是接通时才占，这样第三通会得到 NO_TRUNK；采纳。被拒绝的建议是用 try/except 包住 handle 吞掉异常来“保证分数”，因为那会掩盖状态机错误，让日志不可信。

## 失败与修复

第一次写自拟测试时用 `pytest student_tests -q -k "atomic"` 运行，输出“3 deselected”，因为测试函数名里没有 atomic 这个词，选择器匹配不到；改成 `-k "partial_owner"` 后正常选中。实现阶段还踩过一个边界：最初把 duration_ms 写成 end_ms 减 answer_ms 且用 `if call.answer_ms` 判断，answer_ms=0 会被当成未应答，导致 0ms 应答的话单时长变 0；改成 `is not None` 判断后，grading/test_records.py 的 test_answer_at_zero 通过。

## 验证证据

分模块运行的命令与结果：`.\.venv\Scripts\python.exe -m pytest grading/test_routing.py -q` 得到 6 passed；`-m pytest grading/test_resources.py -q` 得到 6 passed；`-m pytest grading/test_records.py -q` 得到 6 passed；`-m pytest grading/test_project.py -q` 得到 20 passed；`-m src.run_experiment` 输出 20/20 scenarios passed，并生成 scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png；最后 `pytest grading student_tests` 全部通过。用 pytest 失败输出保存在 .tdd 目录，作为两项 TDD 的红阶段证据。
