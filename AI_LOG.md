# AI_LOG

## 需求澄清
依据实验四PRD与README，目标是实现8分机、2条模拟中继的教学交换机，闭环包括用户事件、号码分析、资源申请、T/S接续、释放、话单、统计和操作台。实施约束为只修改四个学生任务模块及新增自拟测试和报告，保留教师框架、测试和场景；姓名、学号、班级、GitHub用户名和PR链接留空。时间使用整数逻辑时钟，不连接真实电话网。

## 建议与决策
采纳按依赖拆分实现：先完成最长前缀号码分析和原子资源池，再以Project串联呼叫生命周期，最后生成话单与验收结果。采纳统一finish作为幂等释放入口，并要求外线ANSWER/HANGUP通过call_id关联。没有直接硬编码场景期望或改评分测试；unknown route与资源竞争通过可执行测试验证。保留操作台原实现，依赖其调用统一Project实例。

## 失败与修复
先提交SPEC/PLAN，再新增两个自拟测试并在尚未实现时运行`python -m pytest student_tests/test_my_cases.py -q`，实际得到2 failed：资源申请和Project事件处理均触发NotImplementedError。测试提交为736bb9d。实现后，另一次整合测试发现结果文件尚未生成，3项保存结果检查因FileNotFoundError失败；运行`python -m src.run_experiment`后重新生成结果，属于运行产物缺失而非业务逻辑缺陷。首次全量测试另有4项因报告文档未创建而失败，补齐五份Markdown文档后再次验证。

## 验证证据
实现提交daf7d69。运行`.venv\\Scripts\\python.exe -m pytest grading/test_routing.py grading/test_resources.py grading/test_project.py grading/test_records.py grading/test_integration.py student_tests -q`得到45 passed。运行`.venv\\Scripts\\python.exe -m src.run_experiment`得到20/20。随后执行`.venv\\Scripts\\python.exe -m pytest grading student_tests -q`，文档完成后最终结果为52 passed。另通过本机操作台API完成1001摘机拨1002、1002应答、推进1000ms及主叫挂机，返回CONNECTED及NORMAL_CLEAR、duration_ms=1000的话单。中继耗尽统计为3次尝试、2次应答、2条中继占用，资源复用话单时长400ms。
