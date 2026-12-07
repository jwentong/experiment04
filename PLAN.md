# PLAN

## 任务分解
1. routing.resolve：号码分析与最长前缀路由
2. resources.ResourcePool.acquire / release：资源归属与原子申请
3. project.Project.handle / dial / answer / finish：整机业务状态机
4. records.make_record / summarize：话单与运行统计
5. student_tests/：至少2个自拟测试，覆盖资源竞争与事件先后
6. 联调：run_experiment 20/20 + 操作台手工验证

## 先后依赖
routing → resources → project → records → 联调。
project依赖routing的返回字典格式和resources的原子接口；
records依赖project产生的ENDED呼叫状态。

## 阶段验收
- routing：pytest grading/test_routing.py -q 全过
- resources：pytest grading/test_resources.py -q 全过
- project/records：run_experiment 至少核心场景通过
- 联调：20/20 + 5个结果文件齐全
