# AI_LOG

## 需求澄清
根据README确认实验目标为完成src/routing.py、src/resources.py、src/records.py、src/project.py，不修改grading预期、不硬编码20个场景结果。需要交付20/20实验结果、完整话单与统计、至少两项自拟测试、五份过程文档和可复核证据。关键澄清边界包括：逻辑时间不能倒退；号码只接受ASCII数字；DIAL和RING计时不重置；外线只有ANSWER/HANGUP控制；本地被叫只能由OFFHOOK应答。

## 建议与决策
采用最小责任边界实现：routing只做号码分析，ResourcePool只做原子归属，records只生成和汇总，Project串联状态机与底层交换模块。拒绝在场景中硬编码passed或话单。finish被选为唯一话路释放、资源释放、计时取消和话单写入入口，保证重复调用幂等。对于忙线被叫仍在有效通话中的情况，释放新呼叫资源后只让其未被其他呼叫占用的摘机分机进入waiting。

## 失败与修复
首轮pytest核心测试只看到四个NotImplementedError基线。修复后路由前缀测试发现90、900未判为INCOMPLETE，原因是前缀合法性只从路由前缀反向判断，不够完整；修改为同时判断digits.startswith(prefix)和prefix.startswith(digits)。整机测试只剩不存在路由组场景失败，修复Project的TRUNK分支：group不是OUT时直接结束NO_ROUTE，不再申请中继。自拟测试首次运行在1300ms截止收号，C2仍为COLLECTING；修正为在1700ms完成9003收号后断言T1。

## 验证证据
独立模块验证命令：.venv/Scripts/python.exe -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q，最终为18 passed。整机验证命令：.venv/Scripts/python.exe -m pytest grading/test_project.py -q，最终为20 passed。全量验证命令：.venv/Scripts/python.exe -m pytest grading student_tests -q。实验导出命令：.venv/Scripts/python.exe -m src.run_experiment。提交前还会核对生成的五个results文件和资源图，实际通过项以最终完整测试摘要为准。
