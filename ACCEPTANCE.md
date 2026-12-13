# ACCEPTANCE

## 验收对照
对照官方评分脚本与20个场景脚本，我们逐一进行了验证。routing中的前缀匹配与本地匹配符合要求；resources中的资源释放无残留；project实现了正常接续、超时和异常释放；records输出的CDR记录准确完整。所有指定的分支和异常流程均测试通过。

## TDD记录一
预期：资源被占用时，新呼叫申请资源失败，不留下部分占用。重复释放只生效一次。
实际：实现后，冲突返回False，owners字典保持不变。重复释放返回0。
失败证据：首次编写时未考虑 keys 中重复元素的情况，导致执行失败。
通过证据：新增判重逻辑抛出 ValueError 后，测试完美通过。
命令：`python -m pytest grading/test_resources.py -q`
提交编号：本次Git Commit哈希值

## TDD记录二
预期：中继全忙时不得破坏已接通呼叫，释放后可复用。旧token不得改变状态。
实际：验证中继耗尽产生NO_TRUNK，原呼叫保持CONNECTED。旧token定时器被正确忽略。
失败证据：编写初版时，呼叫ID从C0开始，导致脚本找不到C1而报KeyError。
通过证据：修改ID生成方式，使首个呼叫为C1后，自拟测试完美通过。
命令：`python -m pytest student_tests -q`
提交编号：本次Git Commit哈希值