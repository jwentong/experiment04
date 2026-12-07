# AI_LOG：真实开发与决策记录

## 需求澄清
用户要求读取原始Word任务书，重点执行第五、六部分，完成代码和实验报告，报告存放E:\Prd\test4\新建文件夹，并明确自行完成后续提交。本次已读取指定原始Word、仓库README和学生Word报告模板，确认两者的接口与验收一致。用户已clone仓库，因此直接在现有工作区工作。通过异步问题询问姓名、完整学号、班级及GitHub用户名，没有收到身份信息时记录为未提供。实验功能由任务书明确，继续完成独立实现与验证，无需等待身份信息。

## 建议与决策
采纳规格先行和逐模块开发：先创建SPEC.md与PLAN.md，随后依次处理资源、路由、话单、呼叫控制，各模块完成后运行相关测试。采纳资源原子检查、按call_id释放、0ms应答使用is not None判断、超时同时检查token和类型的建议，分别防止部分占用、越权清理、漏算应答与旧事件误释放。保留教师框架和grading，源码只修改四个规定文件。

没有执行任务书中的阶段提交与最终提交命令，因为用户明确自行处理提交；不创建虚构提交编号，也不把基础HEAD冒充开发提交。没有从examples复制参考结果，所有结果由当前Project生成。用真实Edge浏览器操作原操作台，既验证页面按钮与接口连接，也保留状态JSON和截图；界面按当前逻辑时间连续发数字，分析时不与脚本每位100ms的时间混淆。

任务边界记录：资源阶段输入为call_id和资源键序列，输出成功与归属表，允许改src/resources.py，异常包括重复键与他人占用，验收python -m pytest student_tests/test_resources_atomic.py grading/test_resources.py -q。路由阶段输入号码与配置表，允许改src/routing.py，异常包括非法字符及重复路由，验收python -m pytest grading/test_routing.py student_tests/test_routing_edges.py -q。话单阶段输入Call、records、owners，允许改src/records.py，验收python -m pytest grading/test_records.py -q。整机阶段输入Kernel事件，允许改src/project.py，验收python -m pytest student_tests/test_project_contention.py grading/test_project.py -q。这些是本次分阶段执行边界的记录，不冒充用户逐字提示词。

## 失败与修复
第一次真实TDD失败是资源测试2 failed，原因是模板acquire尚未实现，完整记录evidence/tdd01_resources_red.log。补充全量检查后再写入、重复键提前拒绝、按归属删除，实现后evidence/tdd01_resources_green.log为8 passed。第二次真实TDD失败是中继竞争测试1 failed，堆栈指向Project.handle未实现，记录evidence/tdd02_project_red.log；实现整机状态机后，evidence/tdd02_project_green.log为21 passed。两次失败均发生在对应实现之前，日志含实际命令、起止时间与退出码，没有事后重建。

补充回归测试发现真实逻辑错误：忙碌被叫1002已经属于C1，C2结束时按号码把1002也加入waiting。预期waiting仅含失败主叫1003，实际多出1002，证据evidence/busy_waiting_red.log。定位到finish直接遍历caller/callee，与资源归属脱节；修改为释放前收集本call_id拥有的user键，再仅标记这些用户。python -m pytest student_tests/test_project_edges.py student_tests/test_project_contention.py grading/test_project.py -q得到29 passed，证据evidence/project_edges_green.log。

读取Word时还遇到PowerShell管道默认编码及Word临时锁文件不是ZIP的问题，改用UTF-8管道并过滤~$临时文件后成功提取原始任务书；没有改动输入文档。初次文件补丁出现绝对路径映射异常，已把本次创建的文件移至正确仓库路径并改用相对路径，验收前确认仓库无异常文件名。上述工具问题未混入功能TDD失败统计。

## 验证证据
所有阶段使用student_tests/capture_run.py捕获真实子进程输出及退出码，日志不允许覆盖，配套JSON记录实际命令和带时区时间。资源红、绿日志依次为tdd01_resources_red.log与tdd01_resources_green.log；整机红、绿日志依次为tdd02_project_red.log与tdd02_project_green.log。routing.log为8 passed，records.log为6 passed，number_resources_final.log为12 passed，scenarios_final.log为20/20。完整验收执行python -m pytest grading student_tests -q，结果见evidence/final_pytest.log及final_pytest.xml。

浏览器证据是evidence/console.log、console_verification.json、console_server.log及四张console_*.png截图，验证真实本地1000ms话单、对端等待挂机、中继耗尽与释放复用，JavaScript页面异常为0。最终本地评分运行python -m grading.run_grading --local，结果见evidence/local_grading.log及.grade/grade_report.json，仅是公开规则本地验证。源码哈希、环境信息及交付文件清单保存在报告目录，提交状态始终为未暂存、未提交，未运行push或PR操作。
