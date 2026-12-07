# ACCEPTANCE

## 验收对照

规格、计划、四个指定源码模块、两项学生自拟测试、报告和五个结果文件均已完成。运行实验入口得到20/20，场景汇总、事件日志、话单、统计和资源时间线图均由本人实现真实生成；Integration的5项一致性测试全部通过。浏览器操作台验证了本地接续、等待挂机、中继耗尽、已有呼叫保护及中继释放复用。最终执行教师规定的`python -m pytest grading student_tests -q`得到52项全部通过，工作区在测试前没有未提交修改。

## TDD记录一

预期：CALL-A占用`user:1001`和`trunk:T1`后，CALL-B申请`user:1002`、`trunk:T1`和`user:1003`应整体失败，资源表必须与申请前完全一致。  
实际：实现前测试在CALL-A首次申请时触发`NotImplementedError`；实现两遍式原子申请后，同一测试通过，失败申请没有写入`user:1002`或`user:1003`。  
失败：首次运行结果为`1 failed in 0.20s`，异常来自教师初始版本的`ResourcePool.acquire()`。  
通过：同一自拟测试结果为`1 passed in 0.03s`，教师`grading/test_resources.py`的6项测试结果为`6 passed in 0.04s`。  
命令：红灯和绿灯均使用`.\.venv\Scripts\python.exe -m pytest student_tests/test_resource_atomicity.py -q`，并使用`.\.venv\Scripts\python.exe -m pytest grading/test_resources.py -q`进行模块验收。  
提交：失败测试提交为`593c85f`，资源池实现提交为`b89a4f5`。

## TDD记录二

预期：1001摘机并拨打1002进入RINGING后，摘机时建立的旧DIAL计时器在5000毫秒到达，系统必须因token或计时器类型已经失效而忽略该事件，呼叫继续保持RINGING，主被叫资源归属不变，并且不能提前生成话单。  
实际：实现前测试在处理0毫秒`OFFHOOK`时因`Project.handle()`未实现而失败；整机控制完成后，同一测试运行至5000毫秒，呼叫仍为RINGING，资源表与旧事件到达前一致，话单列表为空。  
失败：红灯结果为`1 failed in 0.21s`，异常是`NotImplementedError: 请完成实验四任务`。  
通过：绿灯结果为`1 passed in 0.08s`，教师整机20项测试全部通过；最终包含全部模块、结果文件、过程文档和两项自拟测试的验收结果为`52 passed in 0.90s`。  
命令：红灯和绿灯均使用`.\.venv\Scripts\python.exe -m pytest student_tests/test_stale_timer.py -q`，整机验收使用`.\.venv\Scripts\python.exe -m pytest grading/test_project.py -q`，最终验收使用`.\.venv\Scripts\python.exe -m pytest grading student_tests -q`。  
提交：失败测试提交为`873443a`，整机实现与通过提交为`69c8846`。