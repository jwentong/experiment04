# PLAN

## 任务分解
1. 实现 `src/routing.py`：完成号码表与路由表的匹配逻辑。
2. 实现 `src/resources.py`：完成资源池的原子申请与释放逻辑。
3. 实现 `src/project.py`：串联核心状态机，处理OFFHOOK、DIGIT、ANSWER、ONHOOK等事件。
4. 实现 `src/records.py`：完成话单生成与运行统计。
5. 编写 `student_tests/` 自拟测试并进行异常场景验证。
6. 联调并运行 20 个场景验证，生成结果文件并完善文档。

## 先后依赖
路由和资源模块不依赖其他复杂逻辑，最先实现。project模块依赖于路由、资源和交换网络底层接口。records模块依赖呼叫状态，在project基本完成后实现。最后进行整体联调与异常并发场景测试。

## 阶段验收
阶段一：跑通 `grading/test_routing.py` 和 `grading/test_resources.py`。
阶段二：跑通 `grading/test_project.py` 和 `grading/test_records.py`。
阶段三：运行 `python -m src.run_experiment` 得到 20/20，生成 5 个结果文件。
阶段四：完成文档填写与自拟测试，提交 PR。