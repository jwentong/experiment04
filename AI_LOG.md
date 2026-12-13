# AI_LOG

## 需求澄清
本实验要求实现一个小型数字程控交换机的核心逻辑，由多个模块协同工作，通过事件队列驱动状态机，并且需要保证资源的原子性和话单的准确性。呼叫控制的流程需严格遵循大纲的接口规范，实现真实状态流转。

## 建议与决策
在实现 `ResourcePool.acquire` 时，为了满足原子性，先遍历检查冲突，如果冲突直接返回 False，确保字典状态不变。在 `Project.finish` 中，加上了状态判重，确保重复调用不会引发错误和重复写话单。

## 失败与修复
在初期编写 `project.py` 时，将本地用户忙的原因码写成了 `NETWORK_BUSY`，导致 `test_busy_preserves` 测试失败。通过查找老师提供的 `scenarios.py` 源码，发现忙的原因是 `USER_BUSY`，随后修改代码并重新跑测试解决。

## 验证证据
执行了 `python -m pytest grading/test_project.py grading/test_records.py -q`，25个核心测试全部通过。执行 `python -m pytest student_tests -q` 显示自拟测试通过。执行 `python -m src.run_experiment` 显示 20 个场景全部 success。