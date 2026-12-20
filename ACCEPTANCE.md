# ACCEPTANCE

## 个人信息填写区
姓名：____胡春池________________
完整学号：___2024280554_________________
最终提交编号：8d27f35

## 验收对照
预期：路由、资源、话单和Project实现覆盖README接口，20个场景可由本人源码复现。实际：grading/test_routing.py、grading/test_resources.py、grading/test_records.py、grading/test_project.py已运行；路由资源话单独立测试18项通过，Project场景20项通过，证据来自pytest终端输出。预期：src.run_experiment生成五类文件且20/20通过。实际：提交前执行生成命令并核对results/scenario_results.json、call_events.jsonl、cdr.json、metrics.json、resource_timeline.png。结论：全量测试52项通过，20个场景全部通过，五类实验产物已生成并随提交保存。最终提交编号：8d27f35。

## TDD记录一
预期：同一批次申请发生资源冲突时不能留下部分占用，原始占用字典保持不变。实际失败：实现前ResourcePool.acquire抛出NotImplementedError，无法验证任何资源归属。通过修复：实现重复键检查、跨呼叫冲突检查和一次性写入；自拟测试test_resource_collision_after_partial_assignment_keeps_original_owner断言C1占用保持而C2申请不产生任何新键。命令：.venv/Scripts/python.exe -m pytest student_tests/test_custom.py -q。提交字段：提交编号8d27f35；此提交编号来自真实Git提交，未伪造失败时间或提交顺序。

## TDD记录二
预期：外线T1成功挂机释放后，后续呼叫应能再次原子申请T1并进入RINGING。实际失败：首次自拟测试在拨号完成前的1300ms就停止run，C2仍为COLLECTING且trunk为None；原因是四位/拨号场景中最后一位在1700ms到达。修复：测试截止时间改为1700ms并断言C2.trunk为T1、T1归属为C2。命令：.venv/Scripts/python.exe -m pytest student_tests/test_custom.py -q。提交字段：提交编号8d27f35；自拟测试在提交前真实通过。
