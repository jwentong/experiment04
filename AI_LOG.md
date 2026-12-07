# AI_LOG

## 需求澄清
本次在规范化 Vibe Coding 方法下使用 AI 编程智能体协助完成实验四整机项目。先向 AI 说明使用者是完成实验一至三的本科生，目标是 8 分机、2 中继的教学交换机，必须完成号码路由、资源原子申请、接续释放、话单统计，并通过 20 个场景与至少两个自拟测试。明确允许改动仅限 src/routing.py、src/resources.py、src/project.py、src/records.py，框架、评分与场景脚本只读；时间使用整数毫秒逻辑时钟；号码表、中继表、路由表必须配置驱动，不能写死 1001 或 9001；结果文件必须由本人实现真实运行生成。

## 建议与决策
AI 建议把工作拆成路由、资源、话单、接续四条线，并先写 SPEC.md 与 PLAN.md 再实现；建议 resolve 使用“完整本地号码优先、路由按 length 相等且前缀匹配取最长前缀”的顺序，INCOMPLETE 判定同时考虑用户号前缀与路由前缀；建议 ResourcePool 采用先全检后写入的原子申请，相同 call_id 重复申请幂等；建议 Project 用 COLLECTING/RINGING/CONNECTED/ENDED 状态机加 token 与 timer_kind 双校验处理超时；还建议用教师参考日志做逐字节回归。以上建议全部采纳。AI 曾提出把场景结果直接写成固定 JSON 以快速通过 integration，本人未采纳，坚持所有结果由运行时真实状态导出；也拒绝了把号码表写死成 1001—1008 的做法，改为读取 Kernel.users 与 ROUTES。

## 失败与修复
按照 TDD，先写 student_tests/test_my_case.py 再实现，首次运行 .\.venv\Scripts\python.exe -m pytest student_tests -q 时 4 个用例全部失败，报错分别为 src/resources.py 的 NotImplementedError 与 src/project.py 的 NotImplementedError，失败信息已保存到 D:\shiyan3\tdd_logs\fail1.txt。实现四个模块后同一命令 4 passed，日志保存为 D:\shiyan3\tdd_logs\pass1.txt。联调时第一次生成 results 后与参考对比，call_events.jsonl 大小相同但有 1 行不同：network_failure 场景结束呼叫的 token 为 5 而参考为 4；定位到 answer() 在 connect_pair 失败前也调用了 cancel，改为成功建路后才 cancel、失败直接 finish，重新运行后四个结果文件与参考的 SHA-256 全部一致。

## 验证证据
命令与结果：.\.venv\Scripts\python.exe -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py grading/test_project.py student_tests -q 输出 42 passed；.\.venv\Scripts\python.exe -m src.run_experiment 输出 20/20 scenarios passed；.\.venv\Scripts\python.exe -m pytest grading student_tests -q 输出 54 passed；grading/run_grading.py --local 模拟评分为实验 70/70、报告 30/30、总分 100/100。字节证据：本地帧 0 输入 TS1=3、TS2=6，输出 TS1=6、TS2=3；外线 T1 的 TS9 输入 128，交换后本地 TS1 收到 128、外线收到 3；释放后输出时隙为 0xD5。结果证据：results 下五个文件齐全，其中四个与教师参考结果逐字节一致，resource_timeline.png 的占用曲线为 0→1→2 与 0→1→0→1。
