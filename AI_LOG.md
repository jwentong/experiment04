# AI_LOG

## 需求澄清
我先向 AI 说明任务边界与约束：给谁用（现代交换原理课程的师生）、解决什么（8 分机 2 中继的整机接续与话单统计）、必须完成什么（routing/resources/records/project 四个文件、20 场景通过、五个结果文件、两个自拟测试）。并明确关键规则：逻辑时钟为整数毫秒、同一毫秒按入队顺序、外线是手动应答的模拟端点、PCM 输入帧 k 在输出帧 k+1 可用、中继按 T1→T2 顺序选择且振铃阶段即占用、finish 必须可重复调用且仍摘机的本地用户进入 waiting。AI 随后追问了 OFFHOOK 与本地应答的区分（被叫摘机视为应答、主叫摘机视为新呼叫）以及 waiting 与 hooks 的关系，确认后开始实现。

## 建议与决策
AI 给出的关键建议有四条，我均采纳并复核。一是 ResourcePool.acquire 先整体检查再一次性写入，保证失败不遗留部分占用，重复申请同一呼叫幂等、keys 重复抛 ValueError。二是 resolve 采用“完整本地号优先、其次最长前缀路由、再判断是否可能继续成号”的三级顺序，避免把 9/90/900 误判为非法。三是 Project 用统一的 handle 分发事件，OFFHOOK 先查是否重复、再查是否被叫应答、最后才新建呼叫；ONHOOK 先置 hooks、再查 waiting、再查活跃呼叫。四是 finish 在释放前先扫描 pool.owners，把仍摘机的本地参与方加入 waiting，避免把对端 hooks 强行清零。我拒绝了一个建议：AI 曾提议在 finish 里直接遍历“caller + callee”加入 waiting，我核对 busy_preserves 场景后发现被叫在 USER_BUSY 时并未被本呼叫占用，不应进入 waiting，遂改为按“本呼叫实际拥有的 user 键”判断。

## 失败与修复
采用 TDD 的两处都有真实的失败记录。第一处 `test_acquire_failure_leaves_no_partial_ownership`：先用尚未实现的 ResourcePool 存根运行，pytest 报 `NotImplementedError` 于 src/resources.py，测试 FAILED；实现原子申请后重跑 1 passed。第二处 `test_trunk_exhaustion_preserves_existing_calls`：同样先对 Project 存根运行得到 `NotImplementedError` 于 src/project.py，测试 FAILED；实现 handle/dial/answer/finish 后重跑 1 passed。联调过程中我还根据教师参考 call_events.jsonl 核对出 make_record 的 callee 应记录“拨打的 digits”而非 None（dial_timeout 时为空串、invalid 时为 '7'），据此把 callee 定为 `callee if callee is not None else digits`，修复后 cdr.json 与教师参考完全一致。

## 验证证据
实现完成后按 PRD 顺序运行并全部通过：`python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q` 得 18 passed；`python -m pytest grading/test_project.py -q` 得 20 passed；`python -m src.run_experiment` 输出 20/20 scenarios passed 并生成五个结果文件；`python -m pytest grading student_tests -q` 得 43 passed（其中 20 场景 + 18 单元 + 2 自拟 + 若干集成/报告）。生成的 scenario_results.json、metrics.json、cdr.json 与 examples/teacher_results 下的参考结果逐字段一致，call_events.jsonl 记录逐事件状态可复核。
