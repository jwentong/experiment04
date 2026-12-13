# AI_LOG

## 需求澄清

工具：DeepSeek Harness 编码助手（deepseek-flash），Python 3.12，pytest 9。任务是实现 8 分机 + 2 中继的教学交换机：`routing.resolve`、`ResourcePool.acquire/release`、`Project.handle/dial/answer/finish`、`records.make_record/summarize`，不改 `kernel.py`、`config.py`、`switch_*.py`、`scenarios.py`、`grading` 与工作流。开工前先把 PRD 中的状态表、20 个场景和 5 个结果文件逐条读了一遍，确认“中继在振铃阶段就占用”“finish 必须幂等”“旧 token 定时器只留日志”三个容易误解的点，再动手。

## 建议与决策

关键建议一：资源申请做成“先全查、再全写”，失败时字典不变，避免半占用；采纳，`acquire` 里先遍历检查 owner，再统一写入。关键建议二：中继按 T1、T2 顺序取空闲者并在拨号完成时占用，使 NO_TRUNK 能在拨号阶段判定；采纳，`_pick_trunk` 按 `self.trunks` 顺序尝试 `trunk:T*`。关键建议三：所有结束路径统一走 `finish`，保证断话路、释放资源、写话单、置 waiting 只做一次；采纳。关键建议四：`summarize` 的 answer_rate 用“已应答呼叫数 / 全部呼叫尝试数”，completed 只数已写话单的呼叫；采纳，并用 metrics.json 的 2/3 核对。

## 失败与修复

**第一次真实失败（TDD）**：先写 `test_duplicate_route_config_is_rejected`，命令 `python -m pytest student_tests -q`，实际报 `Failed: DID NOT RAISE <class 'ValueError'>`，说明 `resolve` 没有校验重复路由。随后在 `resolve` 开头按 `(prefix, length)` 去重并抛 ValueError，重跑转为通过。**第二次真实失败（TDD）**：先写 `test_hangup_only_applies_to_trunk_calls`，同一条命令报 `assert 'ENDED' == 'CONNECTED'`，本地通话被外线 HANGUP 误拆。修复方式是在 `_external` 的 HANGUP 分支先判断 `call.trunk` 是否为空，为空直接返回；重跑 4 项全部通过。两次失败与通过的命令输出分别保存在 `exp04/tdd_fail.log` 与 `exp04/tdd_pass.log`。

**调试过程**：首次跑 20 场景时只有 15 个通过，trunk_pcm 显示 C1 在拨到 `90` 时就被判 INVALID。定位到路由的“仍可能成长”判断写成了 `prefix.startswith(digits)`，方向反了；改成 `digits.startswith(prefix)` 后 20 个场景全过。

## 验证证据

手算：本地通话帧 0 的 TS1=3、TS2=6，输出帧 1 的 TS1=6、TS2=3；外线 T1 的 TS9=128，输出链路 0 的 TS1 为 128、链路 1 的 TS9 为 3；800 ms 应答、1200 ms 挂机，话单时长 400 ms。实际命令与输出：

```
python -m pytest grading/test_routing.py grading/test_resources.py grading/test_project.py grading/test_records.py -q
38 passed

python -m pytest student_tests -q
4 passed

python -m src.run_experiment
20/20 scenarios passed

python -m pytest grading student_tests -q
45 passed

python grading/run_grading.py --local
实验 70/70，报告 30/30，总分 100/100
```

证据文件：`results/scenario_results.json`（20 项）、`results/call_events.jsonl`（逐事件快照）、`results/cdr.json`（话单）、`results/metrics.json`（trunk_exhaustion 统计）、`results/resource_timeline.png`（中继占用阶梯）。
