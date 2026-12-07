# ACCEPTANCE

## 验收对照
预期：四个核心模块按README接口实现，20个场景通过并生成可复查结果。实际：路由、资源、记录、Project逻辑已实现，场景命令`python -m src.run_experiment`报告20/20，生成结果JSON、JSONL、话单、统计和PNG。失败：完整套件首次运行时六个报告测试因过程文档缺失失败；补齐后`python -m pytest grading student_tests -q`以52项通过。证据：grading测试输出与results目录。实现提交编号：`f45d4c786ecc858619b23d627712a79cef544954`（本地，未推送）。

## TDD记录一
预期：当呼叫B申请的多项资源中有一项已归呼叫A时，B申请失败且owners完全不变。失败：实现前命令`python -m pytest student_tests\\test_project_edges.py -q`中，本测试因`ResourcePool.acquire`抛出NotImplementedError而失败。修复：实现先验证所有资源归属、再统一写入。通过：实现后该测试在`python -m pytest grading\\test_routing.py grading\\test_resources.py grading\\test_records.py grading\\test_project.py student_tests -q`中通过。实现提交编号：`f45d4c786ecc858619b23d627712a79cef544954`。

## TDD记录二
预期：T1与T2都占用后，第三通呼叫结束为NO_TRUNK，已有两通仍保持RINGING且两条中继归属不变。失败：同一实现前命令中，本测试因`Project.handle`抛出NotImplementedError而失败。修复：Project按T1、T2次序原子申请，申请失败时仅清理第三通自身资源。通过：实现后该测试在上述针对性pytest命令中通过，断言C1/C2仍振铃，C3结束且保留T1/T2所有者。实现提交编号：`f45d4c786ecc858619b23d627712a79cef544954`。
