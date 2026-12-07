# PLAN

## 任务分解

1. 路由模块：实现 resolve，覆盖空串、合法前缀、本地号、自呼、出局最长前缀、非法字符和配置号码。
2. 资源模块：实现 ResourcePool.acquire 与 release，保证重复键报错、原子申请、同呼叫重复申请和按所有者释放。
3. 话单模块：实现 make_record 与 summarize，处理已应答、未应答、0 ms 应答、活动呼叫、中继数量、接通率和结束原因统计。
4. 整机模块：实现 Project.handle、dial、answer、finish，串联 OFFHOOK/ONHOOK、DIGIT、ANSWER/HANGUP、TIMEOUT、资源预留、双向 T/S 和 waiting 集合。
5. 验证与文档：补全 5 份过程文档、至少 2 项自拟测试，运行 20 个场景并生成 5 个结果文件。

## 先后依赖

先完成 ResourcePool，因为 Project 的本地被叫和中继选择都依赖原子资源申请。再完成 routing，因为 Project.dial 需要根据 resolve 的结果决定本地、出局、忙线或 NO_ROUTE。records 依赖 Call 字段和 ENDED 状态，应在 Project.finish 之前完成。最后实现 Project，把事件、资源、T/S、定时器和话单串起来，再运行场景、集成测试和文档检查。文档中的实际结果必须在代码和场景运行之后填写，不能提前写“全部通过”。

## 阶段验收

路由、资源、话单分项测试必须先通过；随后运行 20 个 Project 场景，确认 20/20。再运行完整 grading 和 student_tests，确认结果 JSON 与再次运行一致，资源图中中继耗尽和释放复用曲线正确。最后运行：

python -m pytest grading student_tests -q
python -m src.run_experiment

阶段验收以实际输出、JSON、日志和自拟测试为准；如果失败，先保留失败信息，再定位修复并重跑。
