# PLAN

## 任务分解

按“先底层后整机”拆成六块：

1. 路由 `src/routing.py`：实现 `resolve`，覆盖完整本地号、自呼、本地前缀、出局长号、非法字符、超长、无路由组，并校验路由表重复配置。
2. 资源 `src/resources.py`：实现 `ResourcePool.acquire` 与 `release`，保证原子申请、幂等重复申请、重复释放返回 0、只释放本呼叫资源。
3. 话单与统计 `src/records.py`：实现 `make_record`（只接受 ENDED）与 `summarize`（attempts、answered、completed、answer_rate、active、trunks_used、duration_ms、reasons）。
4. 业务主流程 `src/project.py`：实现 `handle` 的事件分发、`dial` 的本地/中继申请、`answer` 的真实 T/S 建路、`finish` 的统一清理与话单。
5. 自拟测试：两条 TDD 用例（路由重复配置、外线事件边界）+ 两条回归用例（中继耗尽不破坏已接通、资源只释放本呼叫）。
6. 文档与结果：运行 `src.run_experiment` 产出 5 个结果文件，撰写 SPEC、PLAN、REPORT、AI_LOG、ACCEPTANCE，并整理 Word 报告。

## 先后依赖

路由与资源是纯函数/纯数据结构，不依赖其他模块，先做；话单依赖 `Call` 字段但与主流程独立，可与资源并行；`project.py` 必须等路由、资源、话单三者就绪后才能联调，因为拨号要用 `resolve`，申请被叫/中继要用 `ResourcePool`，结束时要用 `make_record`。集成场景依赖主流程与实验二的 `connect_pair`/`disconnect_pair`；结果文件依赖 20 个场景全部通过；文档依赖真实运行数据，因此放在最后写，避免先写结论再补数据。

## 阶段验收

阶段一（路由+资源）：`python -m pytest grading/test_routing.py grading/test_resources.py -q` 全部通过，并手工核对 `9001` 返回 TRUNK、`1001` 在跨局时返回 SELF_CALL。
阶段二（话单）：`pytest grading/test_records.py -q` 通过，重点核对 answer_ms=0 时时长仍按 end_ms 计算。
阶段三（主流程）：`pytest grading/test_project.py -q` 的 20 项全过，并抽查 local_pcm、trunk_pcm 的字节。
阶段四（集成）：`python -m src.run_experiment` 输出 20/20，5 个结果文件齐全；`pytest grading -q` 全绿。
阶段五（交付）：4 个自拟测试通过，五份文档无占位符，Word 报告与 Markdown 内容一致，PR 标题符合“现代交换实验04-姓名-学号”。
