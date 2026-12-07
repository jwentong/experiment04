# AI_LOG

## 需求澄清

使用工具是 WorkBuddy 的 Agent 模式，工作目录为实验仓库的本地克隆。关键提示词是："先阅读 README.md 与实验 PRD，列出 src 下所有未实现函数与它们的调用关系；确认时钟为整数毫秒、共有 20 个验收场景、所有结果必须来自真实 Project 状态；先跑一次基线测试并保存失败日志，再按 routing、resources、records、project 的顺序实现，每一步运行对应 pytest。"澄清结论有四条：ANSWER 与 HANGUP 只对外线生效，本地被叫应答靠 OFFHOOK；DIAL 是从摘机起 5000ms 的总时限，输入数字不重置；只提交四个源码文件，辅助函数必须写在文件内部；Word 报告给教师阅读，自动评分只读五份 Markdown，两者数字必须一致。

## 建议与决策

采纳的建议：第一，用单调递增 token 加 timer_kind 判断超时是否仍然有效，而不是从事件队列里删除旧事件，这样既不改动 Kernel 也不影响同毫秒事件的顺序；第二，`finish` 做成幂等，重复调用直接返回 False，保证重复挂机只写一条话单；第三，仍摘机的用户放进 waiting 集合，等真实 ONHOOK 才恢复，避免同一用户被两通呼叫同时使用；第四，出局按 sorted(trunks) 顺序尝试，保证每次运行的选路结果一致；第五，把号码分析做成纯函数，便于六条用例独立验证。拒绝的建议：把挂机对端的 hooks 直接改成 0。理由是 README 明确要求不得强行修改对端 hooks，若这样做，仍在摘机的对端会被当作已挂机，可以立刻重复发起呼叫，导致同一用户出现两通呼叫，也会让 wait_onhook 场景失败。另一条被拒绝的是把 20 个场景的期望结果直接写进代码，这违反"禁止硬编码场景结果"的约束，云端重跑会暴露。

## 失败与修复

第一次失败是基线测试：`pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q` 报 18 项 `NotImplementedError`，日志保存在 `evidence/01-baseline-fail.txt`，这是预期中的起点，用来证明后续实现真实发生。第二次失败是自拟测试写错：`test_no_trunk_leaves_no_residue` 最初只跑到振铃阶段就断言 `len(s.tables.pairs)==2`，实际为 0，原因是振铃阶段尚未建立话路，属于断言条件不完整而不是实现错误，修复方式是先补两通 ANSWER 事件再断言，并增加 C1、C2 仍为 CONNECTED 的检查。第三次失败在提交环节：`git push` 到 github.com 反复报 `Recv failure: Connection was reset`，而 `api.github.com` 正常，于是改用 GitHub Git Data API 依次创建 blob、tree、commit 再更新分支引用。第四次失败是推送后 PR 显示 8 个文本文件全行重写，差异为 +763/−53，定位到 `core.autocrlf=true` 使工作区是 CRLF 而库内是 LF，修复方式是改用 `git show HEAD:<path>` 取出库内 LF 内容重新上传，差异收敛为真实的 +728/−18。

## 验证证据

基线证据：`pytest grading/test_routing.py grading/test_resources.py grading/test_records.py -q` 得到 `18 failed`，全部为 NotImplementedError。实现后证据：同一命令得到 `38 passed`；`pytest grading student_tests -q` 得到 `47 passed`，除 6 项 report 检查外全部通过。场景证据：`python -m src.run_experiment` 输出 `20/20 scenarios passed`，并生成 results 下五个文件；`pytest grading/test_integration.py -q` 5 项通过，证明保存的结果与重跑结果一致。手算证据：`evidence/verify_handcalc.py` 输出 19/19 项通过，覆盖帧 0 的 3 与 128、双向 6/3 与 128/3、释放后 213、复用曲线 0 到 1 到 0 到 1、trunk_exhaustion 六个统计值和首条话单 400ms。操作台证据：通过 HTTP 接口走完 1001 拨 1002 的完整呼叫，推进 1000ms 后挂机，`duration_ms=1000`，6/6 项核对通过。云端证据：PR #12 的评分评论显示实验 70/70，提交编号 7344be1。
