# PLAN

## 任务分解
任务分为四个核心模块。routing.py实现号码合法性、本地号码判断和最长前缀路由；resources.py实现资源键到call_id的原子登记与按呼叫释放；records.py负责已结束呼叫话单和运行统计；project.py负责事件分发、呼叫生命周期、计时令牌、接续和资源回收。另外补充两项学生测试，运行20个整机场景并生成五个结果文件，最后填写规约、报告、AI日志和验收记录。

## 先后依赖
先完成号码分析与资源池，因为Project的本地/中继接续必须以这两个结果为前提。随后完成话单字段与统计，使每个结束路径能够形成可核验记录。再实现OFFHOOK、DIGIT、ANSWER、HANGUP和TIMEOUT事件，以及finish这一唯一释放入口。模块测试通过后进行场景联调，联调通过后运行导出脚本并检查JSON、日志和资源图。过程文档最后依据真实命令输出更新。

## 阶段验收
号码与资源阶段运行grading/test_routing.py和grading/test_resources.py，要求全部通过。呼叫与话单阶段运行grading/test_project.py、grading/test_records.py和student_tests，要求全部通过。整机阶段运行src.run_experiment，要求控制台输出20/20并生成完整结果目录。最终运行pytest grading student_tests -q，同时检查工作区没有修改教师Grading测试，结果图形尺寸与内容符合资源占用阶梯要求。
