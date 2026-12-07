# AI_LOG

## 需求澄清
根据实验四PRD确认使用者为完成现代交换原理课程的学生，目标是让本地操作台和确定性场景脚本共享真实交换状态。必须完成四个核心源码模块、20场景运行结果和至少两项自拟测试。用户明确要求只准备本地代码与测试，网页提交、推送和PR不会由本次操作代替。教师Grading目录视为只读验收依据，不修改预期结果。

## 建议与决策
号码路由采用完整本地号码优先、完整出局路由最长前缀优先，再判断仍然可能合法的前缀。资源池先建立待申请键列表并检查所有所有者，只有全部可用或同属当前呼叫时才统一写入。呼叫业务使用call_id作为资源所有者，并用单调递增的令牌区分有效TIMEOUT。finish作为唯一结束入口，统一处理断话路、取消计时、waiting标记、资源释放和一次性话单写入。这些决策都直接影响PRD要求的原子性和重复事件安全性。

## 失败与修复
第一次运行完整Grading得到50 failed，原因是四个目标模块仍抛出NotImplementedError，结果与过程文档也尚未生成。实现首版后运行单元测试与自拟测试得到19 passed、1 failed；日志显示主叫资源键误写为分机号，导致1002被同一呼叫错误判忙。将新呼叫编号提前生成为C1并用于pool.acquire后，该测试转为通过，20个场景随后全部通过。整机测试也用于检查中继忙时不破坏已接通呼叫以及旧令牌不结束正常通话。

## 验证证据
自拟测试使用命令python -m pytest student_tests -q -p no:cacheprovider，首次得到2 failed，修复后得到2 passed。模块命令python -m pytest grading/test_routing.py grading/test_resources.py grading/test_records.py student_tests -q -p no:cacheprovider得到20 passed。导出命令python -m src.run_experiment输出20/20 scenarios passed，并生成results下五个文件；四个JSON/JSONL结果与教师参考结果一致。HTTP操作台联调完成了1001拨1002、1002应答、推进1000ms和1001挂机，话单时长为1000ms。最后执行python -m pytest grading student_tests -q得到52 passed。
