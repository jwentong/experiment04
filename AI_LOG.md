# AI_LOG

## 需求澄清
先向AI说明用途：8分机2中继的教学交换机，给课堂演示与自动评分使用，必须完成号码分析、原子资源、接续与话单，禁止写死场景结果。AI反问三点：中继在振铃阶段还是接通阶段占用；被叫挂机而主叫仍摘机时如何处理；重复或过期的TIMEOUT是否改变状态。按README确认：振铃即占用中继，仍摘机方进入waiting，旧token不改状态不改资源。

## 建议与决策
AI建议资源与呼叫解耦，用call_id作为owners的值并在finish里统一release，采纳。建议把号码分析后的两个分支拆成_ring_local与_seize_trunk，采纳，便于单独断言。建议把completed定义为已结束呼叫数，因为trunk_exhaustion期望completed=1而两通成功呼叫仍在进行，采纳。建议给占用曲线加平滑与抖动避免视觉误导，拒绝，规范要求阶梯图且坐标可核对。

## 失败与修复
第一次运行自拟测试，3条全部报NotImplementedError（src/project.py:25），属预期的TDD红灯。实现后test_waiting_user_cannot_be_called仍失败，实际waiting为{'1002'}，根因是测试把挂机方写成了主叫1001，而waiting只记录仍摘机的一方；把ONHOOK对象改为1002后通过。该次失败定位在测试断言而非实现，未改动源码。

## 验证证据
命令 .venv/Scripts/python.exe -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py student_tests -q 输出21 passed；pytest grading/test_project.py 输出20 passed；pytest grading/test_integration.py 输出5 passed；python -m src.run_experiment 输出20/20 scenarios passed 并生成5个结果文件。提交f583959包含四个源码文件、自拟测试与results。
