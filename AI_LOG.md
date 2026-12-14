# AI_LOG

## 需求澄清
需求澄查确认给李思航（学号2024280018）完成仓库LSH6113/experiment04的实验代码、实验报告和AI协作记录。目标是先满足README中的四个学生源码模块接口，再生成20场景结果和规定文档，不允许把教师结果或预期结果写死。范围包括ASCII号码、原子资源池、呼叫状态机、话单统计、TDD和最终提交，不要求改动grading目录或实现真实电话网。

## 建议与决策
采用逐模块修改：routing负责号码分析；resources负责键归属；Project负责真正的状态迁移、计时和交换；records负责CDR与摘要。建议保留Kernel和交换框架，只在业务边界做实现；完成项目后再补student_tests和文档。拒绝了直接复制examples或只修改场景布尔值的方案，因为云端会重跑所有公开和自拟测试，必须让状态来自真实Project、ResourcePool和Tables。

## 失败与修复
初次运行pytest发现环境没有pytest，创建了本地.venv并按requirements.txt安装依赖。首次整套模块测试暴露make_record访问不存在的call.called属性，随后同时兼容callee和called字段并回退digits，修复后grading公开测试中模块部分均通过。运行src.run_experiment时发现绘图脚本假定所有自定义日志都有stats键，改为只读取带snapshot的日志条目，保留逻辑时间和阶梯占用数据。所有修复都重跑对应测试，不修改grading预期。

## 验证证据
使用 .venv/bin/python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py grading/test_project.py grading/test_integration.py -q 完成模块与整合验证；使用 .venv/bin/python -m src.run_experiment 实测输出20/20 scenarios passed。最终使用 .venv/bin/python -m pytest grading student_tests -q 执行公开评分和自拟测试。结果文件位于results目录；测试失败原因、修复位置和通过输出可通过pytest终端及Git提交记录复核，未上传密钥、口令或账号凭据。
