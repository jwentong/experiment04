# ACCEPTANCE

## 验收对照
已按照实验规范完成8个本地分机与2个中继资源的分配与路由解析。代码通过 `pytest student_tests` 验收，确保资源池的原子性、最长前缀路由匹配、以及底层话单生成逻辑符合规范要求。

## TDD记录一
预期：测试资源池的原子申请逻辑。呼叫C1占用了trunk:T1后，C2申请[trunk:T1, trunk:T2]必须失败，且不能造成T2的泄漏。重复的keys必须抛ValueError。
实际：实现 ResourcePool.acquire 时，先检查所有键是否被其他 call_id 占用，若可用则循环写入。
失败：在未实现代码前，运行 `pytest student_tests/test_my_resources.py -q`，报错 `NotImplementedError`。
通过：完成代码后，重跑上述命令，输出 `2 passed in 0.01s`。
命令：.\.venv\Scripts\python.exe -m pytest student_tests/test_my_resources.py -q
提交：Initial commit for resources

## TDD记录二
预期：测试号码路由的最长前缀匹配。拨打99123时，应该匹配到 prefix='99' 的路由组 'OUT2'，而不是 prefix='9' 的组。
实际：实现 resolve 函数时，对 routes 中匹配当前 digits 前缀且长度一致的项，按前缀长度倒序排序，取最长的一项。
失败：未实现前运行 `pytest student_tests/test_my_routing.py -q`，报错 `NotImplementedError`。
通过：完成代码后，重跑上述命令，输出 `1 passed in 0.01s`。
命令：.\.venv\Scripts\python.exe -m pytest student_tests/test_my_routing.py -q
提交：Initial commit for routing