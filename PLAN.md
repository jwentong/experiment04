# PLAN

## 任务分解
任务分为五个模块：第一，实现 src/routing.py 的 resolve，完成 ASCII 数字校验、本地号码与自呼识别、路由最长前缀匹配、INCOMPLETE 与 INVALID 判定，并兼容可变的用户表和路由表。第二，实现 src/resources.py 的 ResourcePool，完成原子 acquire、重复键校验、同呼叫重复申请和按 call_id 精确 release。第三，实现 src/records.py 的 make_record 与 summarize，保证仅 ENDED 呼叫生成话单，未应答时长为 0，统计字段完整。第四，实现 src/project.py 的 finish、answer、dial、handle，串联收号、路由、被叫或中继资源申请、振铃、接通、挂机与超时清理。第五，编写至少两个自拟测试并补齐五份过程文档与结果文件。

## 先后依赖
routing.py 与 resources.py 互不依赖，可并行先行完成，因为 project.py 的拨号与资源申请直接依赖二者的返回结构和异常约定。records.py 的 make_record 依赖 Call 的 ENDED 状态和字段定义，summarize 依赖 calls、records、owners 三个输入，可独立于 project.py 先完成并由 kernel.snapshot 调用。project.py 必须在 routing、resources、records 完成后进行整机联调，因为 finish 会同时调用 cancel、pool.release、disconnect_pair 和 make_record。最后依赖 project.py 跑通 20 个场景，再补 student_tests 与 REPORT、AI_LOG、ACCEPTANCE 中的真实证据。

## 阶段验收
第一阶段运行 pytest grading/test_routing.py 与 grading/test_resources.py，确认号码分析和资源原子申请全部通过。第二阶段实现 records.py 后检查 make_record 对非 ENDED 呼叫抛 ValueError、未应答 duration_ms 为 0、0ms 应答有效，并核对 summarize 的 attempts、answered、completed、active、trunks_used、duration_ms、reasons。第三阶段运行 python -m src.run_experiment，确认 20 个场景全部 passed 并生成五个结果文件。第四阶段运行 pytest grading student_tests -q，确认全部测试通过且五份 Markdown 文档无占位提示、章节字数和证据字段满足要求，最后提交 PR。
