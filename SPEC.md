# SPEC

## 用户与场景
本实验面向李思航（学号2024280018），用户是操作台中的1001至1008八个本地分机以及T1、T2两条外线中继。实现覆盖摘机、收号、本地应答、外线应答、呼叫时钟、挂机释放、收号超时、振铃超时、非法号码、自呼、忙线、并发通话、中继耗尽和复用等真实场景。验收以Project与Kernel真实状态为依据，不允许硬编码场景结果，并要求20个场景、话单、PCM和资源图可复现。操作和场景时间均使用整数毫秒逻辑时钟。

## 范围与约束
范围包括号码分析、资源原子申请、呼叫状态迁移、双向交换表接续、话单和统计，以及命令行结果导出。外线只是可手动应答的模拟端点，不接真实电话网；不要求线程、实时调度、麦克风、SIP或云端部署。每帧输入在下一逻辑帧可用，输出不得修改预留时隙。云端评分只读取src/routing.py、src/resources.py、src/project.py、src/records.py及规定的文档和结果文件，其他界面改动不能替代核心实现。

## 关键决策
调用resolve区分ASCII本地号码、前缀收号、非法号码、自呼和最长前缀路由；路由组只允许OUT作为完成本地中继选择。ResourcePool先校验全部键再一次性写入，冲突不产生部分占用，同一呼叫重复申请保持幂等。Project统一通过finish实现状态结束、计时取消、交换表断开、资源释放和单次话单写入。号线资源和呼叫状态同时校验后再接续，旧token和旧timer类型的超时事件必须忽略，真实ONHOOK才能清除waiting。

## 验收标准
预期通过grading下routing、resources、project、records、integration全部公开测试，通过student_tests至少两个自拟测试；src.run_experiment输出20/20，生成四个JSON/JSONL和一个宽度不低于800、高度不低于400的PNG资源图。话单的answer_ms、end_ms和duration_ms必须来自逻辑时钟，未接通为0时长；中继耗尽时NO_TRUNK不得破坏已占用呼叫。最后运行python -m pytest grading student_tests -q并保存通过输出，且git状态只保留本实验需要的文件。
