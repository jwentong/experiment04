# PLAN

## 任务分解

T1 阅读 README 与 PRD，定位 `src/` 下九个待实现函数：`routing.resolve`、`ResourcePool.acquire`、`ResourcePool.release`、`records.make_record`、`records.summarize`、`Project.finish`、`Project.answer`、`Project.dial`、`Project.handle`。T2 实现号码分析，覆盖 INCOMPLETE、INVALID、SELF_CALL、LOCAL、TRUNK 五种返回。T3 实现资源池的原子申请、幂等申请与按呼叫释放。T4 实现话单生成与八项统计。T5 实现整机业务：摘机建呼叫、收号递进、本地与被叫忙判断、T1→T2 出局选路、应答建话路、挂机与超时清理、幂等收尾。T6 运行 20 个场景并导出 `results/` 五个文件。T7 编写至少两个自拟测试，针对资源竞争与事件先后。T8 写五份过程文档并提交。

## 先后依赖

T2、T3、T4 三个模块之间没有相互依赖，可以并行实现，因为它们只处理纯数据，不触碰事件队列。T5 必须等三者完成，`Project.handle` 需要 resolve 的判定结果、acquire 的成败和 make_record 的字段。T6 依赖 T5，`src/scenarios.py` 的 20 个场景只有整机可用时才能跑通，其中 `local_pcm`、`concurrent_local` 还依赖 `switch_connections.connect_pair` 真正写对 T/S 控制表。T7 依赖 T5，自拟测试要构造并发与释放时序。T8 依赖前七步的真实输出，文档中的数字必须能追溯到命令输出与结果文件。

## 阶段验收

第一阶段验收命令 `pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q`，通过标准是 18 项全绿，未实现时应看到 18 项 `NotImplementedError`，先保存这份失败日志作为 TDD 证据。第二阶段 `pytest grading/test_project.py -q`，标准是 20 个场景全部通过。第三阶段 `python -m src.run_experiment`，标准是打印 `20/20 scenarios passed` 且 `results/` 下生成 `scenario_results.json`、`call_events.jsonl`、`cdr.json`、`metrics.json`、`resource_timeline.png` 五个文件。第四阶段 `pytest grading student_tests -q`，标准是 47 项全部通过（含 integration 与 student_submission）。第五阶段核对 `metrics.json` 的六个数值与 README 手算一致，并用 `evidence/verify_handcalc.py` 复核字节与占用曲线。第六阶段推送后查看 PR 机器人评论，实验分应为 70/70。
