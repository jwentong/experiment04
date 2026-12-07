# ACCEPTANCE

## 验收对照
预期号码分析支持动态用户表、动态最长前缀和ASCII数字限制；实际已通过教师路由测试。预期资源申请原子化且按call_id释放；实际部分冲突后owners保持原状，重复申请与重复释放行为符合要求。预期本地、中继、超时、网络拒绝和并发场景共享真实Project状态；实际20个场景全部通过，话单与教师参考文件一致。预期导出五个结果文件；实际scenario_results.json为20/20，metrics.json符合2/3接通率和两条中继占用，resource_timeline.png尺寸为1500×900。完整pytest得到52 passed，HTTP联调得到1000ms话单。当前提交范围保留给用户本人在网页完成，PR标题需按本人姓名和完整学号填写。

## TDD记录一
预期：先占用user:1002，再由C2申请user:1001和user:1002时，C2不得留下部分占用，池中只能保留user:1002到C1。失败：实现前运行自拟测试，pool.acquire直接抛出NotImplementedError。通过：实现先检查全部键再统一写入后，该测试断言申请返回False且owners完全不变。命令：python -m pytest student_tests/test_my_cases.py::test_partial_resource_request_keeps_existing_owner -q -p no:cacheprovider。测试文件为student_tests/test_my_cases.py，用户尚未代替本人执行最终网页提交。

## TDD记录二
预期：本地呼叫在800ms应答后运行到10400ms，旧RING计时器不得把CONNECTED改为ENDED，资源和T/S双向关系应继续保留。失败：实现前同一命令因Project.handle抛出NotImplementedError而失败，暴露业务状态机尚未接通。通过：实现令牌取消和接续后，通话保持CONNECTED，answer_ms为800，双方资源归属仍为C1且pairs数量为一。命令：python -m pytest student_tests/test_my_cases.py::test_old_ring_timer_does_not_end_connected_call -q -p no:cacheprovider。提交前还将运行完整pytest grading student_tests。
