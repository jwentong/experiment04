# AI_LOG

## 需求澄清
向 AI 说明：实现一台 8 分机、2 中继的教学交换机的四个文件（routing、resources、records、project），只改这四个文件，不改 grading 与工作流；要求先解释接口与状态表，再按一次一个模块实现。

## 建议与决策
AI 建议号码分析按“完整本地号优先、再最长前缀出局、否则 INCOMPLETE/INVALID”；资源申请先全查再写入；拨打完整号码后取消收号计时并进入 RINGING；结束统一走 finish。我对照 README 状态表与公开测试后采纳，并补充了“重复摘机采样忽略、仍摘机用户进入 waiting”的边界。

## 失败与修复
首次跑 `pytest grading/test_project.py -q` 时，部分场景因未在结束前释放资源而失败；报错显示 owners 残留。修复 finish：先 disconnect_pair、再 release 本呼叫资源、取消定时器、标记 ENDED 并写话单；重跑后 20 项场景全部通过。

## 验证证据
运行 `python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q` 18 项通过；`python -m pytest grading/test_project.py -q` 20 项通过；`python -m src.run_experiment` 输出 20/20 并生成 5 个结果文件；最后 `python -m pytest grading student_tests -q` 全部通过。
