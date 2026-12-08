# AI_LOG

## 需求澄清

先读 README.md、SPEC.md 与教师 PRD，把边界问清楚：只允许改 routing.py、resources.py、project.py、records.py 四个文件；Kernel、switch_*、scenarios、server 由教师提供，云端用教师版本重跑，因此接口不能自己发明，必须与 `Kernel.enqueue/arm/cancel/run` 和 `Call` 的字段严格对齐。确认三个关键约束：时间一律整数毫秒且不可倒退；一个事件是一次状态迁移，不做线程与实时调度；20 个场景的 `passed` 由真实状态与 PCM 字节判定，不能写死。

## 建议与决策

采纳「主叫摘机即占用自己」的做法：OFFHOOK 时申请 `user:主叫`，号码收齐后再一次性申请被叫或中继，这样资源池只需保证一次原子写入，忙时不会留下半占用。把 `connect_pair` 放到 answer 而不是 dial：只有应答时才真正建立话路，失败才能落到 `NETWORK_BUSY`，正好对应 `network_failure` 场景提前占用 `t_maps[0][2]=8` 的注入方式。

拒绝在收号时重置 5000ms 计时器：DIAL 是总时限，若每位数字都重排定时器，`dial_timeout` 就不会在 5000ms 结束。号码完整时先 `cancel` 再 `arm RING_TIMEOUT`，让旧 token 失效，`stale_timer` 在 10400ms 才不会误判。`finish` 首行判断 `ENDED` 直接返回，保证重复挂机只断一次话路、只写一条话单。

## 失败与修复

第一次执行 `.\.venv\Scripts\python.exe -m src.run_experiment` 在 `scenarios.py:18` 抛出 `KeyError: 'C1'`。定位到三处不一致：`Project.handle` 直接按属性访问 `e.call`，而 Kernel 交给它的是字典事件；从未创建 `Call`，所以 `s.calls` 是空字典；还调用了 Kernel 不存在的 `resource_pool`、`now_ms`、`set_timer`，状态用了 PCM 空闲码 `IDLE` 而不是 `COLLECTING`。修复为按 `kind` 分发、OFFHOOK 生成 `C{n}` 并 `arm DIAL`、用 `self.pool/self.arm/self.cancel/self.now`，超时事件校验 `token` 与 `timer_kind`。同时把 records 的 `bill_ms` 改为 `duration_ms`，并把 `make_record` 的返回值真正 `append` 到 `self.records`，否则话单永远为空。

## 验证证据

命令与真实输出：`python -m src.run_experiment` → `20/20 scenarios passed`；`python -m pytest grading -q` → 45 passed，仅报告文档相关的 5 项失败；补齐 PLAN 的占位词后为 46 passed、4 failed（缺 REPORT/AI_LOG/ACCEPTANCE）。分组运行 `pytest grading/test_routing.py grading/test_resources.py -q` → 12 passed，`pytest grading/test_project.py -q` → 20 passed，`pytest grading/test_records.py -q` → 6 passed，`pytest grading/test_integration.py -q` → 5 passed。另用脚本逐字段比较 `results/cdr.json` 与 `examples/teacher_results/cdr.json`，输出「cdr一致」，15 条话单全部相同。
