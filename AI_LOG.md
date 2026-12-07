# AI_LOG

## 需求澄清

开始实现前先把 `README.md`、`docs` 中的 PRD 与 `grading/` 下的测试通读一遍，列出三处需要澄清的地方，再向使用者确认。

第一处是 `Call.callee` 的语义：号码分析对出局号码也返回 `target`，但呼叫对象其实是中继而不是某个分机，因此要确认出局呼叫是否应该把 `callee` 写成 `9001`。第二处是失败呼叫是否计入 `attempts`：`USER_BUSY`、`NO_TRUNK`、`INVALID` 这些没有接通的尝试，接通率的分母要不要算进去。第三处是呼叫结束时仍摘机的一方如何处理：直接把 hooks 置 0 会让操作台的采样与内核状态打架，需要确认是否引入 `waiting` 集合。

确认依据是 README 第 3、4 节与 `grading/test_records.py`：`summarize` 的 `attempts` 取 `calls` 全部呼叫，`callee` 取拨打的 digits，`waiting` 用于仍摘机的本地用户。由此确定实现方向，并把结论写进 SPEC 的“关键决策”。

## 建议与决策

资源键统一成 `user:<分机号>` 与 `trunk:<中继名>`，用户资源和中继资源共用一张 `owners` 表，这样“主叫 + 被叫/中继”可以一次 `acquire` 完成，统计 `trunks_used` 时数 `trunk:` 前缀即可。这个方案被采纳；备选方案是给用户和中继各建一张表，但那样原子性要跨两张表维护，容易残留，被否决。

定时器采用 token 校验：`arm` 自增 token 并记录类型，`cancel` 再自增，`TIMEOUT` 事件同时核对 token 与 kind。采纳的理由是它同时解决“旧定时器迟到”和“类型不符”两种异常，且不需要维护定时器句柄表。

`Call.callee` 只在本地号码成功占用到被叫资源后写入，出局呼叫保持为空，对端由 `trunk` 表示。这个决定是在比对教师参考日志后确定的：最初版本对所有号码都写 `callee`，日志里 21 行与参考不同，改成“本地占用成功才写”后逐行一致。

## 失败与修复

第一次失败是 TDD 的红灯阶段：`project.py`、`resources.py` 等仍是 `NotImplementedError` 桩函数，执行 `python -m pytest student_tests -q` 得到 4 个失败，报错为 `NotImplementedError: 请完成实验四任务`，真实输出保存在 `evidence/tdd_red.txt`。这说明测试确实在调用真实接口，而不是直接断言常量。

第二次失败是行为与参考不一致：实现完成后 20 个场景全部通过，但与 `examples/teacher_results/call_events.jsonl` 逐行比对时有 21 行不同，差异全部集中在 `calls[].callee` 字段——我的出局呼叫与 USER_BUSY 呼叫都写了 callee，参考实现保持为空。修复方式是只在 `_seize_local` 成功占用被叫后写 `c.callee`，重新生成结果后 150 行日志逐行相同，三个 JSON 也一致。

第三次是排查顺序问题：一开始把 `finish` 里的“置 ENDED 再写话单”写成先写话单，`make_record` 因为状态不是 ENDED 抛 `ValueError`；改为先置状态与 `end_ms`、再 `make_record`，并在 `finish` 入口判断 `state == 'ENDED'` 直接返回，保证幂等。

## 验证证据

分模块验证：`python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py grading/test_project.py -q`，38 项全部通过，输出 `38 passed`。

自拟测试验证：先跑红灯，`python -m pytest student_tests -q` 得到 `4 failed`，日志见 `evidence/tdd_red.txt`；实现后重跑得到 `4 passed`，日志见 `evidence/tdd_green.txt`。

整机验证：`python -m src.run_experiment` 输出 `20/20 scenarios passed`；随后 `python -m pytest grading student_tests -q` 全绿。把 `results/scenario_results.json`、`results/metrics.json`、`results/cdr.json` 与教师参考结果比较，逐字段一致；`results/call_events.jsonl` 的 150 行逐行比对差异为 0。

文档验证：`python -m pytest grading/test_report.py -q`，6 项全过，说明五份文档的章节结构、最小长度与证据字段齐全。
