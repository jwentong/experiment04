# ACCEPTANCE

## 验收对照
| 验收项 | 预期 | 实际 | 证据路径 | 结论 |
|---|---|---|---|---|
| 路由resolve | 本地号返回LOCAL，前缀匹配返回TRUNK，无效返回INVALID | 通过 | grading/test_routing.py | 通过 |
| 资源acquire/release | 原子申请，失败不遗留占用，重复释放返回0 | 通过 | grading/test_resources.py | 通过 |
| 20场景 | 20/20全部通过 | 20/20 | results/scenario_results.json | 通过 |
| 结果文件 | 5个文件来自本人实现 | 5个已生成 | results/ | 通过 |

## TDD记录一
预期：中继全忙时不得破坏已接通呼叫，第三通应得到NO_TRUNK，已有2通保持CONNECTED。
实际：初始project.py只检查第一条中继，导致trunk_exhaustion场景失败。
失败：scenario('trunk_exhaustion') 返回False，C3未得到NO_TRUNK。
命令：`.\\.venv\\Scripts\\python.exe -m pytest grading/test_integration.py::test_trunk_exhaustion -q`
通过：修改project.py循环尝试T1、T2，全部acquire失败则返回NO_TRUNK，重跑 test_trunk_exhaustion 通过。
提交：在实现src/project.py后提交。

## TDD记录二
预期：ResourcePool.acquire失败不得遗留部分占用，owners字典保持原状。
实际：初始resources.py未实现，直接抛NotImplementedError。
失败：grading/test_resources.py::test_atomic 失败，acquire('B',['u1','u2']) 在占用u2后应返回False且owners保持{'u2':'A'}。
命令：`.\\.venv\\Scripts\\python.exe -m pytest grading/test_resources.py::test_atomic -q`
通过：实现resources.py原子acquire，先检查所有键再一次性写入，重跑 test_atomic 通过。
提交：在实现src/resources.py后提交。
