# AI_LOG

## 需求澄清
在实现前需澄清：resolve函数对空串和合法前缀应返回INCOMPLETE而非INVALID；acquire对相同call_id的重复申请应幂等成功；TIMEOUT事件必须匹配call_id和token，旧token或类型不符时保持状态不变。finish必须可重复调用，第一次写话单后不再修改；仍摘机的本地用户进入waiting，只有真实ONHOOK后才能再次使用，不得把对端hooks强行改为0。

## 建议与决策
决定采用一次性原子申请资源，避免部分占用导致资源泄漏；路由采用“优先完整本地号，其次最长前缀，否则INCOMPLETE/INVALID”；中继按T1、T2顺序选首个可用，振铃阶段已占用；超时按DIAL（5000ms）和RING（10000ms）分别处理，DIAL为从摘机起的总收号时限，数字输入不重置。

## 失败与修复
初始版本project.py中，dial在TRUNK路由时未循环尝试T1、T2，导致trunk_exhaustion场景中只检查第一条中继，第三通未得到NO_TRUN�。修复后循环所有中继名称，首个acquire成功即进入RINGING，全部失败则返回NO_TRUNK。另一处失败：finish重复调用时未守护state=='ENDED'，导致重复释放写多条话单；已在_finish_call开头加入state检查，重复调用直接返回。

## 验证证据
运行 `.\\.venv\\Scripts\\python.exe -m pytest grading/test_routing.py grading/test_resources.py -q` 得到12个通过。运行 `.\\.venv\\Scripts\\python.exe -m src.run_experiment` 得到 `20/20 scenarios passed`，生成 results/scenario_results.json、results/call_events.jsonl、results/cdr.json、results/metrics.json、results/resource_timeline.png。运行 `.\\.venv\\Scripts\\python.exe -m pytest grading student_tests -q` 全部通过。
