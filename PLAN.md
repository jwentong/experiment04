# PLAN

## 任务分解
将整个实验拆分为如下独立子任务：
任务A：阅读PRD，完善SPEC.md规格文档，确认全部接口输入输出约束。
任务B：实现routing.py中的resolve号码分析函数，完成号码路由逻辑。
任务C：实现resources.py ResourcePool资源池acquire、release接口，完成第一个TDD测试，验证申请部分失败不会遗留资源占用。
任务D：实现project.py Project类handle、dial、answer、finish，实现完整呼叫状态机流转。
任务E：实现records.py make_record、summarize，实现话单生成与指标统计。
任务F：编写student_tests下至少2个自定义测试用例（中继全忙保护、重复finish幂等），完成第二个TDD。
任务G：整机联调，执行run_experiment跑通全部20场景，核对results输出文件、资源图、cdr话单数据。
任务H：Web操作台手动验证本地呼叫、出局中继呼叫；补全全部过程文档 SPEC、AI_LOG、ACCEPTANCE、REPORT.md。
任务I：git提交全部代码产物，创建PR提交到教师仓库，检查GitHub Actions评分结果。

## 先后依赖
任务A必须最先完成，明确需求后再写代码。
任务B（路由）和任务C（资源池）可以并行开发；
任务D（project呼叫业务）**依赖B、C完成**，号码解析和资源申请是呼叫控制的底层基础。
任务E话单模块依赖D，只有呼叫状态机正确流转，才能产生ENDED状态呼叫对象生成话单。
任务F单元测试依赖B/C/D/E编码完成。
任务G整机联调依赖全部编码与自测用例完成。
任务H、I放在最后，所有功能验证通过后补齐文档并提交PR。

## 阶段验收
- 阶段1(A)：SPEC.md全部章节完成，每段满足字数约束，明确接口行为，没有遗留占位提示。验收：人工阅读核对规格文档。
- 阶段2(B)：执行`pytest grading/test_routing.py`路由相关用例全部通过，支持最长前缀、自呼、收号未完成、非法号码。
- 阶段3(C)：执行`pytest grading/test_resources.py`全部通过；TDD测试：资源申请其中一个被占用时，全部资源不被占用，测试可以复现失败，实现代码后测试通过。
- 阶段4(D)：呼叫状态流转正常：摘机收号、振铃、接通、挂机、各类超时，finish重复调用不会重复释放资源。
- 阶段5(E)：make_record仅接受ENDED呼叫；summarize输出attempts、answered、answer_rate等统计字段与预期一致。
- 阶段6(F)：student_tests至少2个用例，`pytest grading student_tests`全部用例运行成功；第二个TDD完成，记录失败、通过现象。
- 阶段7(G)：`python -m src.run_experiment`输出20/20场景通过；results五个文件完整，核对中继耗尽、中继复用资源时间线图数值。
- 阶段8(H)：Web操作台本地通话、出局中继呼叫可正常工作；SPEC、PLAN、AI_LOG、ACCEPTANCE、REPORT全部文档完成。
- 阶段9(I)：git提交所有代码与产物，PR标题格式正确；Actions评分流程成功运行。
