# 验收记录

## 验收对照

| 验收项目 | 预期 | 实际和证据 | 结论 |
|---|---|---|---|
| 整机联调 | 所有 20 个规定场景均满足其断言 | python -m src.run_experiment 输出 20/20 scenarios passed，results/scenario_results.json 列出逐项结果 | 通过 |
| 中继耗尽 | 前两通保留占用，第三通被拒绝 | results/metrics.json 记录 attempts=3、answered=2、completed=1、active=2、trunks_used=2，NO_TRUNK 有一条，已结束总时长 0 ms | 通过 |
| 释放复用 | 已释放的 T1 可由下一通选取 | results/call_events.jsonl 的 trunk_reuse 场景在 400、1200、1700 ms 后占用依次为 1、0、1；results/resource_timeline.png 下图与此相符 | 通过 |
| 话单计时 | 已应答按两时刻之差计费，未应答为零 | results/cdr.json 的 trunk_reuse/C1 在 800 ms 应答、1200 ms 结束，计 400 ms；trunk_exhaustion/C3 未应答，计 0 ms | 通过 |
| 交换字节 | 输入帧 0 的相反端点字节在帧 1 可用 | 本地 1001、1002 分别收 6、3；外线 1001、T1 分别收 128、3。外线释放后两端恢复 213。对应 local_pcm、trunk_pcm、trunk_release 场景和控制表快照 | 通过 |
| 拆线与异常 | 忙呼、交换网拒绝和无效超时不伤及其他呼叫；重复释放只写一条话单 | busy_preserves、network_failure、stale_timer、duplicate_release 等逐项结果与事件快照可在 results/ 对照 | 通过 |
| 网页操作台 | 本地计时 1 秒，挂机后对端等待；中继满时拒绝第三通 | 用 Edge 点击 1001 拨 1002，逻辑 0 ms 应答，1000 ms 挂机，话单 1000 ms，1002 再次挂机后恢复。两条外线接通后 C3 得 NO_TRUNK，释放 C1 后 C2 继续通话，C4 复用 T1。35 个事件请求返回 HTTP 200 | 通过 |

## TDD记录一

功能是跨呼叫的部分资源冲突和重试。预期 C2 在最后一个键 T1 上遇到 C1 后，自己的原分机、空闲的 T2 与已占的 T1 均保持调用前的归属；C1 释放后重试可成功。测试提交 f50d0a2，首次命令 python -m pytest student_tests/test_contention.py -q -p no:cacheprovider，实际失败在 src/resources.py:10 的 ResourcePool.acquire，抛出 NotImplementedError。实现提交 0a925de 改为整组预检，释放按所有者筛选。通过命令 python -m pytest grading/test_routing.py grading/test_resources.py student_tests/test_contention.py::test_partial_retry_keeps_other_call_and_releases_only_own_keys -q -p no:cacheprovider，实际输出 13 passed，包含该自拟用例。

## TDD记录二

功能是同毫秒应答与超时。预期应答先入队则 C1 在 10400 ms 接通，无结束话单；超时先入队则 C1 以 NO_ANSWER 结束，随后 1002 摘机形成 C2，1001 仍等待真实挂机。测试提交 f50d0a2，首次命令 python -m pytest student_tests/test_contention.py -q -p no:cacheprovider，实际失败在 src/project.py:25 的 Project.handle，抛出 NotImplementedError。接续提交 d338406 沿用教师队列，在实际处理事件时核对呼叫状态、计时器种类与代次。通过命令 python -m pytest grading/test_project.py student_tests/test_contention.py::test_answer_and_ring_timeout_in_both_orders_at_same_millisecond -q -p no:cacheprovider，实际输出 21 passed，包含两种相反顺序的断言。
