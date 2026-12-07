# AI_LOG 小型数字程控交换机综合项目

姓名：张志伟　学号：2024280016

## 需求澄清
我先阅读课程PRD、README、config和scenarios，明确系统边界是八个本地分机、两条中继和可手动应答的模拟外线。关键澄清点包括：时间必须是整数毫秒的逻辑时钟，事件按入队顺序处理；号码表和路由表可以被额外测试替换，不能写死1001或9001；Project必须调用真实的T/S交换模块；场景结果不能硬编码。根据这些约束，我把工作拆成routing、resources、records、project四块，并确认提交只需四个源码文件、两项自拟测试和五份Markdown文档。

## 建议与决策
我采纳了“资源申请先整体检查再一次性写入”的建议，因为部分占用会在失败后留下泄漏。主叫摘机时立即占用user资源，本地被叫和出局中继都在振铃阶段占用，这样能保证忙检测与资源归属一致。finish采用幂等设计，只有第一次调用会断话路、释放资源、取消计时和写话单。对于仍摘机的本地用户，我用waiting集合阻止其再次被呼叫，只有收到真实ONHOOK后才移除。话单时长使用answer_ms is not None判断，避免0ms应答被误当成未应答。

## 失败与修复
在初始框架上运行自拟测试时，ResourcePool.acquire和Project.handle都抛出NotImplementedError，证明测试确实能捕获未实现行为。实现后重新运行通过。开发中还处理了两个易错点：一是重复OFFHOOK不能创建第二个呼叫，也不能把已接通用户重新拉入收号；二是旧token或类型不符的TIMEOUT必须保持状态和资源不变，不能误释放正在通话的链路。针对这些点，我在handle中先检查hook和呼叫状态，再比较token与timer_kind。

## 验证证据
路由、资源、话单测试命令为python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q，实际结果为18 passed。接续测试命令为python -m pytest grading/test_project.py -q，实际结果为20 passed。整机运行命令为python -m src.run_experiment，实际输出20/20 scenarios passed并生成五个结果文件。自拟测试命令为python -m pytest student_tests -q，实际结果为2 passed。最终全量命令python -m pytest grading student_tests -q用于提交前复核。
