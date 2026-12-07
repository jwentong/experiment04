# AI_LOG

## 需求澄清

先阅读 README.md、SPEC_TEMPLATE.md 与 src 下待实现文件，围绕“给谁用、解决什么、必须完成什么”向 AI 提问并要求澄清，主要澄清了三点。第一，号码分析的优先级——“完整本地号码”和“完整路由”谁优先、部分号码何时算继续收号，结论是完整本地号优先，随后在长度吻合的路由上取最长前缀，余下再看是否仍可延伸成本地号或收满路由前缀。第二，`callee` 字段的含义，运行期本地被叫填被叫号码、外线呼叫是否填 digits，结论是外线运行期保持 None，仅在话单里用 digits 作为 callee。第三，waiting 集合的归属——是“所有曾参与呼叫且仍摘机的分机”还是“进入过业务状态的分机”，对照教师参考日志确认是复现“进入过预留状态且仍摘机”的分机，USER_BUSY 场景下主被叫都进 waiting，但既有被叫不受影响。这些澄清写进了 SPEC.md 的“关键决策”。

## 建议与决策

AI 给出的若干建议中被采纳或拒绝的理由如下。采纳“先写自拟测试再实现”的 TDD 建议，因为资源原子性和中继耗尽保护最容易在重构时回归，先锁定断言能在实现前暴露 NotImplementedError。采纳“ResourcePool 先整体检查后一次性写入”的建议，因其天然满足原子申请且重复释放只需按 owners 过滤。采纳“finish 幂等、不带自循环清理”的建议，理由是可重复调用且避免与 snapshot 统计重复计数。拒绝“把 ENDED 呼叫从 self.calls 删除”的建议，因为 summarize 需要 attempts 与 answered 分母、cdr 需要历史，删除会破坏统计。拒绝“在 OFFHOOK 时用一个 pending 标志而不是新建 C 编号”的建议，因为 README 明确要求生成唯一 C 编号。还拒绝了“硬编码 1001/9001 以简化实现”的诱惑，改为一律读 users 与 routes，以通过改表测试。

## 失败与修复

开发中出现的真实失败及修复过程如下。第一次运行 `python -m pytest student_tests -q -p no:cacheprovider` 得到 3 failed，报 `NotImplementedError`，来自 resources.py 与 project.py 的占位实现，这是预期的 TDD 失败基线。实现后 `grading/test_routing.py` 的 test_prefix 与 test_invalid 失败：部分号码 90、900 被判 INVALID、全角数字未拒绝，且 test_longest 报 KeyError。定位后把路由命中改为 `digits.startswith(prefix) and length==length` 取最长，部分号码用 `digits.startswith(prefix)` 判断可延伸，并在入口用 `digits.isascii() and digits.isdigit()` 拒绝非 ASCII 数字。随后 test_longest 仍失败，发现我把路由组名当作 kind 返回，改为固定 `kind='TRUNK'` 并携带 group。test_wait_onhook 失败，调试发现 `_reserved` 未覆盖 CONNECTED，补上后通过。最后逐行比对教师 call_events.jsonl 时发现 19 行 callee 不同，去掉对 c.callee 的赋值后 150 行完全一致。

## 验证证据

验证证据均为本人本机真实命令与输出。`python -m pytest grading/test_routing.py grading/test_resources.py -q -p no:cacheprovider` 全部通过；`python -m pytest grading/test_records.py -q` 6 passed；`python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py grading/test_project.py student_tests -q` 得到 41 passed；`python -m src.run_experiment` 输出 `20/20 scenarios passed` 并生成 results/ 五个文件；`python -m pytest grading/test_integration.py -q` 5 passed；`python -m pytest grading student_tests -q` 在补齐三份文档后全绿。逐文件比对结果：`scenario_results.json`、`cdr.json`、`metrics.json` 与 examples/teacher_results 相等，`call_events.jsonl` 差异由 19 行降到 0 行。操作台经 /api/event 验证 1001 拨 1002、1002 应答为 CONNECTED，推进 1 秒后 1001 挂机话单 duration_ms=1000，1002 进入 waiting 且 hook 仍为 1。完整校验命令为 `python -m pytest grading student_tests -q -p no:cacheprovider`。
