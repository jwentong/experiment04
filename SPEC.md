# SPEC

## 用户与场景
使用者是课堂演示的学生与课后自动评分的教师端。操作台对8个分机摘机、拨号、挂机，外线侧手动模拟应答与挂机；评分流程用确定性场景脚本在无网络容器内复跑同一份实现。典型场景为1001拨1002的本地通话、1001拨9001的中继出局、中继全忙时第三通被拒绝、以及挂机后仍摘机的waiting状态。

## 范围与约束
只实现routing、resources、records、project四个文件，kernel、config、switch_*、scenarios、server保持教师版本。时间统一用整数毫秒逻辑时钟，不引入线程、真实定时器或随机数。号码表与路由表从self.users、self.routes读取，禁止写死1001或9001。资源申请必须原子，异常路径不得留下部分占用。

## 关键决策
号码分析先判完整本地号，再按长度命中路由取最长前缀，仍可能成号判INCOMPLETE，否则INVALID。资源以call_id为归属值，用户键user:xxxx、中继键trunk:Tx，finish一次性release。计时靠token递增失效，旧TIMEOUT只比较token与timer_kind，不做任何状态改动。waiting只记录仍摘机的本地用户，真实ONHOOK才清除，不修改对端hooks。

## 验收标准
20个场景脚本全部passed，run_experiment输出20/20并生成5个结果文件。routing、resources、records、project四组测试逐条通过。trunk_exhaustion统计为attempts=3、answered=2、completed=1、active=2、answer_rate=2/3、trunks_used=2、duration_ms=0。本地通话PCM双向字节互换，释放后回到0xD5。重复释放与重复摘机不产生第二条话单。
