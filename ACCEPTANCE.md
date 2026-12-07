# ACCEPTANCE

## 验收对照
对照场景表，本地互拨、外线出局、无人应答、中继耗尽等 20 个场景的状态转移、资源释放、话单字节均符合预期。所有输出文件已生成于 results 目录。

## TDD记录一
中继耗尽场景。预期：第三通呼叫返回 NO_TRUNK 且不影响前两通。实际：通过命令 `.\.venv\Scripts\python.exe -m pytest grading/test_project.py::test_trunk_exhaustion` 进行测试，结果为通过。提交编号为 e1e263e。

## TDD记录二
网络拒绝场景。预期：T 表冲突时返回 NETWORK_BUSY 并清理。实际：通过命令运行测试，起初因未检查 connect_pair 返回值导致失败，修复后测试通过。提交编号为 e1e263e。