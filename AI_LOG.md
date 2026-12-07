# AI_LOG

## 需求澄清
使用 AI 辅助理解 Vibe Coding 的流程，重点是实现资源池的原子分配与话单的统计。

## 建议与决策
AI 建议在资源申请时，先完整遍历一遍 keys，确保全部空闲后再一次性写入，以保障原子性。我采纳了此建议。在状态机设计中，AI 提醒需处理重复摘机和旧定时器干扰，我增加了 token 校验和 waiting 集合进行拦截。

## 失败与修复
在 project 模块初次测试时，出现了 KeyError，因为框架 serial 从 0 开始导致第一个呼叫是 C0。修复了生成规则后通过。另外网络拒绝场景需判断 connect_pair 的返回值，修正后 20/20 全部通过。

## 验证证据
运行了 pytest grading/test_project.py 确认 20 个场景全绿。运行 run_experiment 生成了正确的 metrics.json 和 CDR 话单记录，证明呼叫接续和计费逻辑无误。