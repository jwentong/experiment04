# PLAN

## 任务分解

把整机拆成六个可独立验收的小任务。任务一“号码分析”：在 src/routing.py 实现 resolve，处理 INCOMPLETE/INVALID/SELF_CALL/LOCAL/TRUNK 与最长前缀，先读 README 第 3 节和 grading/test_routing.py 确定边界。任务二“资源归属”：在 src/resources.py 实现 ResourcePool.acquire/release，保证原子申请、幂等重复申请、重复键报错、只删本呼叫。任务三“话单统计”：在 src/records.py 实现 make_record 与 summarize，处理未应答、0ms 应答、零尝试分母，并由 Kernel.snapshot 调用。任务四“呼叫状态机”：在 src/project.py 实现 handle 对 OFFHOOK/ONHOOK/DIGIT/ANSWER/HANGUP/TIMEOUT 的分派，以及 dial/answer/finish 三个内部动作，串起号码分析、资源申请、connect_pair、计时器与清理。任务五“TDD 自拟测试”：在 student_tests/ 下写至少两个真实调用接口的测试，分别锁定“部分申请失败不残留占用”和“中继耗尽时不破坏已接通呼叫”，先跑出失败再修到通过。任务六“联调与结果”：运行 20 场景、生成 results/ 五个文件、启动操作台手工验证、补齐五份过程文档并本地评分。

## 先后依赖

任务一与任务二相互独立，可并行；但任务三的 summarize 依赖 Call 字段定义（由 kernel 提供）和 ResourcePool.owners 的键格式（user:1001、trunk:T1），所以任务二要先确定键命名，任务三才能正确统计 trunks_used。任务四是全局依赖点：它导入 resolve、make_record、connect_pair、ResourcePool，必须等任务一、二、三完成后再写，否则会反复返工。任务五的 TDD 要在任务二（资源）和任务四（接续）之前先写测试并保留失败证据，实现完成后再重跑保留成功证据。任务六最后执行，依赖前五个任务全部完成，因为 20 场景会同时检验号码、资源、接续、话单和 PCM 字节。总体依赖链是：键格式约定 →（任务一、二、三）→ 任务四 → 任务五回填证据 → 任务六联调与文档。

## 阶段验收

阶段一验收号码与资源：运行 `python -m pytest grading/test_routing.py grading/test_resources.py -q`，应看到全部通过，且 test_configured 在改表后仍认 2002 为本地。阶段二验收话单：运行 `python -m pytest grading/test_records.py -q`，覆盖应答时长、零时长、0ms 应答有效、非 ENDED 抛 ValueError、零尝试 answer_rate=0.0。阶段三验收接续：运行 `python -m pytest grading/test_project.py -q`，20 个场景全绿，重点看 trunk_exhaustion、trunk_reuse、network_failure、duplicate_sample、stale_timer。阶段四验收结果文件：运行 `python -m src.run_experiment` 输出 20/20，再运行 `python -m pytest grading/test_integration.py -q` 确认 results/ 五文件与重算一致。阶段五验收自拟测试：运行 `python -m pytest student_tests -q -p no:cacheprovider` 通过，并确认失败/通过两次运行记录已写入 ACCEPTANCE.md。阶段六验收操作台与文档：`python -m src.server` 后浏览器验证 CONNECTED 与 duration_ms=1000，最后 `python -m pytest grading student_tests -q` 与 `python -m grading.run_grading --local` 全绿并得到实验满分。
