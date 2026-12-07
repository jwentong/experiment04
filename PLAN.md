# PLAN

## 任务分解
1. 完成resolve号码分析和最长前缀路由，先通过routing测试。2. 实现ResourcePool原子获取与按归属释放，验证冲突和幂等。3. 按Kernel事件队列实现Project呼叫生命周期、超时、waiting用户及本地/外线接续。4. 实现ENDED话单及运行统计。5. 编写至少两项反例测试，运行场景导出日志、话单、统计与资源曲线。6. 按学生Word模板填写并生成实验报告，最后检查文档要求和工作区范围。

## 先后依赖
路由依赖config提供的users与routes；资源池独立，可先测试后由Project复用。Project依赖路由、资源池、Call/Kernel接口、T/S连接服务和话单函数，故在前两项完成后联调。统计依赖话单字段与pool owners，结果生成依赖Project与全部场景正确。报告与ACCEPTANCE依赖实际测试输出，避免预先写成通过。操作台已有前端与服务端，最后用真实HTTP操作验证本地呼叫和外线呼叫。

## 阶段验收
阶段一：routing与resources定向测试通过，且原子失败前后owners一致。阶段二：records边界和统计测试通过。阶段三：20个确定性场景、PCM字节、话单和释放资源均符合README。阶段四：全量grading和两个student_tests通过，run_experiment生成5个真实结果文件。阶段五：操作台可接通1001至1002并生成正确时长话单；SPEC、PLAN、REPORT、AI_LOG、ACCEPTANCE与Word报告均完成，个人身份信息留空。
