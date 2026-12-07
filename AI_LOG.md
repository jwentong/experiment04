# AI_LOG

## 需求澄清
本次依据README实现路由、资源池、整机呼叫控制和话单统计，目标是让20个场景由真实Project状态产生，而不是写入固定结果。边界包括八个本地用户、两条模拟中继、逻辑时钟和可重复清理。公开成绩涉及姓名与完整学号，README已增加授权及受限发布提醒；自动评分流程本次没有改造。

## 建议与决策
采用“测试先行、接口不扩张”的实现方式。局部被叫及中继资源一次性申请，失败后finish仅释放当前呼叫拥有的部分；连接成功才记录answer_ms；trunks_used按当前owners中的中继键统计，以便资源曲线在释放时回落。按要求保留T1优先、T2其次，并让超时通过token和类型双重校验。

## 失败与修复
实现前运行`python -m pytest student_tests\\test_project_edges.py -q`，两项测试因ResourcePool.acquire和Project.handle抛出NotImplementedError失败。首次运行时环境没有pytest，随后按requirements.txt安装依赖并重跑。完成实现后，针对性测试通过；完整测试第一次运行的六项失败是因为过程文档尚未创建。补齐文档后，`python -m pytest grading student_tests -q`全套52项通过。

## 验证证据
实现后的命令`python -m pytest grading\\test_routing.py grading\\test_resources.py grading\\test_records.py grading\\test_project.py student_tests -q`通过40项；`python -m src.run_experiment`输出20/20并生成五个results文件；`python -m pytest grading student_tests -q`通过52项。已创建本地实现提交`f45d4c786ecc858619b23d627712a79cef544954`，尚未推送；该提交编号仅用于本地记录。
