# ACCEPTANCE

## 验收对照
预期：姓名李思航、学号2024280018对应本次实验；四个学生源码模块完整实现；20个场景通过；规定结果文件真实生成；文档结构和最低字数满足要求。实际：已在原仓库LSH6113/experiment04中修改src/routing.py、src/resources.py、src/project.py、src/records.py及run_experiment绘图入口，并在SPEC、PLAN、REPORT、AI_LOG和student_tests中补齐交付。失败：环境缺少pytest，首次测试无法启动；修复为创建.venv并安装requirements。失败：make_record曾访问不存在的called属性且run_experiment假定日志都有stats；分别修复后重跑。通过：模块公开测试通过，src.run_experiment得到20/20。命令：.venv/bin/python -m pytest grading student_tests -q；提交：以git log -1查看最终提交编号并以git status确认工作区完成。

## TDD记录一
预期：busy_preserves证明目标分机正忙时，第三方拨号失败原因为USER_BUSY，原有C1保持CONNECTED且原交换表pair仍存在，两个呼叫资源不能互相覆盖。实际：新增和现有场景先运行项目测试时已有反例通过；自拟test_busy_user_does_not_disconnect_existing_local_call在1001与1002接通后由1003拨打1002，断言C2为USER_BUSY、C1仍CONNECTED且C1 pair存在。失败：初始实现可能直接占用资源或强制接续，公开项目测试中的busy_preserves用例可暴露原呼叫被破坏。通过：修正Project的被叫hook、waiting和ResourcePool.acquire检查后该测试通过。命令：.venv/bin/python -m pytest student_tests/test_project_edge_cases.py -q。提交：记录在最终实验提交中。

## TDD记录二
预期：stale_dial_timeout证明旧DIAL超时事件只应在匹配活跃收号计时器时生效，振铃或接通后的旧令牌不得改变呼叫状态和交换表。实际：新增test_stale_dial_timeout_does_not_interrupt_ringing先建立本地呼叫并应答，再注入旧token和DIAL的TIMEOUT，断言C1仍CONNECTED且交换pair保留。失败：若TIMEOUT只看call_id不检查token和timer_kind，可能会错误结束接通呼叫。通过：Kernel Project组合检查e.token==c.token且e.value==c.timer_kind，旧事件被忽略后测试通过。命令：.venv/bin/python -m pytest student_tests/test_project_edge_cases.py -q。提交：记录在最终实验提交中。
