# AI_LOG

## 需求澄清

使用 OpenAI Codex 辅助完成实验四的小型数字程控交换机综合项目。目标是让 8 个本地分机和 2 条模拟中继通过事件驱动完成路由、资源申请、双向 T/S 接续、释放、话单和统计。只允许修改 routing.py、resources.py、records.py、project.py、五份过程文档和自拟测试；runtime、switch_*、scenarios、server、grading 与工作流保持教师版本。所有时间和结果必须来自真实 Project 状态，不能用硬编码场景结果。

## 建议与决策

AI 建议先完成 ResourcePool，因为本地被叫和出局中继都依赖“先检查全部键、再一次写入”的原子资源申请；随后实现 resolve，按完整本地号优先、出局最长前缀匹配；records 只对 ENDED 呼叫写单，duration_ms 从 answer_ms 计算；Project 只有在 connect_pair 成功后才进入 CONNECTED，finish 必须幂等并清理 T/S、owners、timer 和 waiting。以上建议已采纳，并在 Project 中把本地被叫、T1/T2 顺序选择、外线 ANSWER/HANGUP 和旧 token 超时处理串联起来。

## 失败与修复

首次在 D 盘嵌入式 Python 中直接运行 pytest 时，子进程无法导入 src，原因是该运行环境的 _pth 未包含实验四项目根目录。修复方式是把实验四根目录加入运行时 sys.path，再运行分项测试；没有修改教师测试、scenarios、runtime 或评分文件。另一个需要特别核查的问题是资源申请的原子性：先检查全部 keys 再写入 owners，避免中继冲突时留下部分占用。修复后资源竞争和 trunk_exhaustion 场景均通过。

## 验证证据

实际运行以下命令：

python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q
python -m pytest grading/test_project.py -q
python -m pytest student_tests -q
python -m src.run_experiment

结果为 routing/resources/records 18 项通过，Project 20 个场景全部通过，自拟测试 2 项通过，run_experiment 输出 20/20 scenarios passed。metrics.json 为 attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、duration_ms=0、reasons={'NO_TRUNK':1}；本地 PCM、外线 PCM、释放复用和中继耗尽均有实际日志和资源图证据。
