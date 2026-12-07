# ACCEPTANCE

## 验收对照
预期：resolve支持本地号、自呼、ASCII数字校验、有效前缀和最长路由前缀；资源冲突必须原子失败；呼叫接通使用真实T/S连接且释放后清空资源；话单只从已结束呼叫生成。实际：路由、资源、呼叫控制、话单和统计公开测试通过，20/20场景通过，五个结果文件已由场景程序生成。证据：grading/test_routing.py、test_resources.py、test_project.py、test_records.py、test_integration.py、results/与student_tests/test_my_cases.py。未执行GitHub PR、Actions和公开身份成绩验证；个人身份资料保持空白。最终实现提交daf7d69，过程文档将在本地继续检查。

## TDD记录一
功能：ResourcePool多资源原子申请。预期：C1占用trunk:T1后，C2申请[user:1001,trunk:T1]应失败，实际owners必须与申请前完全相同。命令：`.venv\\Scripts\\python.exe -m pytest student_tests/test_my_cases.py -q`。首次失败：测试在pool.acquire首个调用处抛NotImplementedError，未实现资源获取；失败测试已提交736bb9d。实现：先检测重复键和所有权冲突，再统一写入；通过：包含两项自拟测试及对应公开用例的定向命令输出45 passed。实现提交daf7d69。

## TDD记录二
功能：未知路由组的拒绝与资源清理。预期：配置MISSING组后拨9001，实际呼叫应以NO_ROUTE结束、owners清空且只增加一条话单。命令：`.venv\\Scripts\\python.exe -m pytest student_tests/test_my_cases.py -q`。首次失败：Project处理首个OFFHOOK时抛NotImplementedError，路由终态和finish尚未实现；失败测试已提交736bb9d。实现：dial识别非OUT路由组并通过统一finish清理；通过：上述定向验证命令运行45 passed，随后全量grading和student_tests运行52 passed。实现提交daf7d69。
