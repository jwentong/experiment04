# 实验四验收记录

姓名：杨欣　学号：2025280305

班级：现代交换原理-星期一致理楼L3-714

## 验收对照
预期：四个指定模块与教师框架兼容，二十个场景通过，五份结果文件来自真实执行。实际：python -m src.run_experiment输出20/20，results内含场景JSON、逐事件JSONL、话单、统计与资源阶梯图；中继耗尽为3次尝试2次接通、2条中继占用，复用话单400ms。python -m pytest grading student_tests -q的本地通过输出见evidence/final_tests.txt。提交：核心实现的本地开发提交为c29975b，完整过程可从开发历史.bundle复核；GitHub首次提交为48c681052816d769dc0dc9df4c54b6a0679b001d，已创建[教师仓库PR #8](https://github.com/jwentong/experiment04/pull/8)，分支为SofiaRuby845/experiment04:submission-2025280305。结论：本地自动验收完成且已提交；云端状态及分数以PR与教师Actions实际记录为准。原始日志和验证JSON保留为本地历史快照，班级已按用户提供的信息补齐为“现代交换原理-星期一致理楼L3-714”。

## TDD记录一
功能：资源冲突时必须原子失败。预期：C1占T1后，C2申请用户1002和T1返回False，owners与申请前完全相同，释放C2返回0。命令：python -m pytest student_tests/test_boundaries.py -q。实际失败：教师ResourcePool.acquire尚未实现，抛NotImplementedError，输出evidence/tdd_red.txt。修改：将重复键校验、全量冲突检查放在字典更新之前，释放只遍历本呼叫所有键。通过：相同测试连同基础测试共14项通过，见evidence/tdd_green.txt。提交：失败记录对应本地开发提交d531c1f，修复并通过对应本地开发提交0ae7fdd，均可从开发历史.bundle复核；测试是在实现前编写和运行的。

## TDD记录二
功能：本地号码优先、最长前缀与ASCII数字校验。预期：用户表为21、91时，91判为LOCAL；981在9与98两条完整路由间选择98，group为B；全角数字判INVALID。命令：python -m pytest student_tests/test_boundaries.py -q。实际失败：教师resolve函数抛NotImplementedError，原始输出evidence/tdd_red.txt。修改：先做字符与完整本地号分析，再筛完整路由并按前缀长度选择，最后判断是否仍可继续收号。通过：相同命令涉及的两项先行用例均通过，连同教师基础测试14项通过。提交：失败记录对应本地开发提交d531c1f，通过对应本地开发提交0ae7fdd，均可从开发历史.bundle复核，未替换预期值或改动grading。


## 逐项场景验收
以下实际结论来自本次实现已保存的二十场景结果，未重写或替换结果文件。命令为 `python -m src.run_experiment`；证据均为 `results/scenario_results.json` 中同名场景，以及 `results/call_events.jsonl` 中的 `scenario` 字段。

| 场景 | 预期 | 实际 | 证据定位 | 结论 |
|---|---|---|---|---|
| local_pcm | TS1收到6、TS2收到3，双向PCM正确 | passed=true | scenario=local_pcm | 通过 |
| local_release | 主叫挂机释放话路和归属，仅写一条400ms话单 | passed=true | scenario=local_release | 通过 |
| peer_release | 被叫挂机同样释放双方资源，话单400ms | passed=true | scenario=peer_release | 通过 |
| duplicate_release | 重复结束不新增话单或二次修改结果 | passed=true | scenario=duplicate_release | 通过 |
| wait_onhook | 仍摘机的对端进入waiting，真实挂机才解除 | passed=true | scenario=wait_onhook | 通过 |
| stale_timer | 过期收号与振铃定时器不清理已接通呼叫 | passed=true | scenario=stale_timer | 通过 |
| concurrent_local | 两通本地呼叫并行，四个方向的PCM均正确 | passed=true | scenario=concurrent_local | 通过 |
| busy_preserves | 被叫忙返回USER_BUSY，不影响原连接 | passed=true | scenario=busy_preserves | 通过 |
| trunk_pcm | 1001接收128，T1的TS9接收3 | passed=true | scenario=trunk_pcm | 通过 |
| trunk_release | 模拟外线挂机释放中继和双向话路 | passed=true | scenario=trunk_release | 通过 |
| trunk_reuse | 旧呼叫释放后，新呼叫可重新获得T1 | passed=true | scenario=trunk_reuse | 通过 |
| trunk_exhaustion | 第三通NO_TRUNK，前两通及其四项资源保留 | passed=true | scenario=trunk_exhaustion | 通过 |
| invalid | 非法号码以INVALID结束并回收资源 | passed=true | scenario=invalid | 通过 |
| self_call | 自呼以SELF_CALL结束，不建立话路 | passed=true | scenario=self_call | 通过 |
| dial_timeout | 从摘机起5000ms未完成收号则DIAL_TIMEOUT | passed=true | scenario=dial_timeout | 通过 |
| no_answer | 振铃10000ms未应答则NO_ANSWER | passed=true | scenario=no_answer | 通过 |
| cancel_ringing | 振铃阶段主叫挂机则CALLER_CANCEL | passed=true | scenario=cancel_ringing | 通过 |
| network_failure | T/S映射拒绝则NETWORK_BUSY并清理本呼叫 | passed=true | scenario=network_failure | 通过 |
| duplicate_sample | 重复摘机不重复建呼叫或重复接续 | passed=true | scenario=duplicate_sample | 通过 |
| no_route | 未知中继组以NO_ROUTE结束并清理 | passed=true | scenario=no_route | 通过 |

## 报告复核
个人信息、规格计划、原理手算、运行图与分析、两项TDD、自拟反例、AI协作和逐项验收均已对照教师规范及Word模板核查。班级按用户原文补齐；新增实际模块关系图，补充关键请求原文和二十场景逐项证据。源代码、教师测试、原始失败日志与结果数据保持原样；此次只补全文档，不把事后整理写成最初开发步骤。
