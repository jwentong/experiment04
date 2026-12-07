# PLAN

## 任务分解

整个实验拆成七个小任务，每个任务都有独立的验收命令。

T1 号码分析：实现 `resolve`，覆盖完整本地号码、自呼、最长前缀路由、INCOMPLETE 与 INVALID 五种判定，并用配置而不是写死号码。

T2 资源池：实现 `ResourcePool.acquire` 与 `release`，重点是“先全检再写入”的原子性与重复释放返回 0。

T3 话单与统计：实现 `make_record` 与 `summarize`，重点是未应答时 `answer_ms=None`、`duration_ms=0`，以及接通率分母为全部尝试。

T4 接续主流程：实现 `Project.handle/dial/answer/finish`，包括摘机建呼叫、逐位收号、申请被叫或中继、振铃与应答、挂机与超时清理、话单落库。

T5 自拟测试：写两个与课堂示例不同的反例，一个针对资源原子性，一个针对中继全忙时不得破坏已接通呼叫。

T6 联调与结果导出：跑通 20 个场景，导出 `results/` 五个文件，核对字节、话单与资源曲线。

T7 过程文档：填写 SPEC、PLAN、REPORT、AI_LOG、ACCEPTANCE，并整理提交。

## 先后依赖

T1 与 T2 是纯函数/纯数据结构，可以先并行做，它们的测试 `grading/test_routing.py`、`grading/test_resources.py` 不依赖其他模块，是最早能变绿的部分。

T3 依赖 `Call` 的字段定义但只读不改，可以紧随其后完成；`records.py` 被 `kernel.snapshot()` 调用，所以 T3 不完成时连场景快照都跑不起来。

T4 依赖 T1（号码分析）与 T2（资源申请），并且要用 `switch_connections.connect_pair` 才能接通话路；因此 T4 必须在 T1、T2 之后。T4 内部也有顺序：先做“摘机建呼叫 + 收号 + 本地接续”，再做“出局与中继”，最后做“超时、旧 token、waiting”这些异常分支，因为异常分支依赖前面建立的状态。

T5 依赖 T4，测试要用真实 `Project` 跑事件序列；但测试本身应当先写、先跑失败，再回到 T4 修实现，形成 TDD 的“红—绿”记录。

T6 依赖 T4 与 T5 全部完成，否则 20 个场景里总会有几个失败；T6 的产物 `results/` 又依赖 T3 的统计字段正确，所以 T6 放在最后跑最省时间。

T7 依赖 T6，因为 REPORT 与 ACCEPTANCE 里的数字必须来自实际运行结果。

## 阶段验收

阶段一（T1+T2）：执行 `python -m pytest grading/test_routing.py grading/test_resources.py -q`，必须 13 项全过；若出现 `NotImplementedError` 说明还有桩函数没替换。

阶段二（T3）：执行 `python -m pytest grading/test_records.py -q`，6 项全过，并手工核对 `summarize([], [], {})` 返回的 `answer_rate` 是 `0.0` 而不是除零异常。

阶段三（T4 本地）：执行 `python -m pytest grading/test_project.py -q -k "local or peer or wait or stale or concurrent"`，本地接续、被叫挂机、等待挂机、旧定时器、并发本地这几项先通过。

阶段四（T4 出局与异常）：执行完整的 `python -m pytest grading/test_project.py -q`，20 个场景全过；此时再执行 `python -m src.run_experiment`，应输出 `20/20 scenarios passed`。

阶段五（T5+T6）：执行 `python -m pytest grading student_tests -q`，全绿；核对 `results/metrics.json` 为 `attempts=3、answered=2、completed=1、answer_rate=2/3`，`results/cdr.json` 中 `local_release` 的 `duration_ms=400`。

阶段六（T7）：执行 `python -m pytest grading/test_report.py -q`，6 项全过，说明文档结构与长度达标。
