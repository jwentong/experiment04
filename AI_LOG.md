# AI协作记录

姓名：杨欣　学号：2025280305

班级：现代交换原理-星期一致理楼L3-714

## 需求澄清
用户提供教师实验规范，并明确姓名为杨欣、完整学号为2025280305。读完文件后确定交付范围包含四个Python源码、二十个仿真场景、至少两项新增测试以及五份Markdown文档。本地阶段未提供班级、GitHub用户名和PR地址，没有猜测或对外发布。随后用户明确要求提交到GitHub，通过连接器确认账号为SofiaRuby845，已创建Fork并提交[教师仓库PR #8](https://github.com/jwentong/experiment04/pull/8)。代码与报告由本次AI会话辅助制作。

## 建议与决策
采纳配置驱动号码分析、先检查后提交资源、统一finish清理和令牌过滤的建议，因为这些设计能直接对应教师接口与并发异常场景。先保存规格计划及新增测试，再运行失败，随后实现基础模块；未修改教师grading测试和交换内核。直接Git克隆因代理不可用失败，改用GitHub连接器按固定提交读取教师文件；没有使用其他同学代码或教师示例结果替代本人运行。

## 失败与修复
最初运行pytest时本机缺少依赖，出现No module named pytest，这是环境失败，不算功能TDD失败。安装依赖后正式执行先行测试，两个用例因教师桩中的NotImplementedError失败，完整输出保存在evidence/tdd_red.txt并先行保存于本地开发提交d531c1f。随后实现原子资源与配置路由，相同用例连同教师基础测试14项通过，输出在evidence/tdd_green.txt，通过对应的本地开发提交为0ae7fdd。这些本地提交可从开发历史.bundle复核，不是Fork分支的提交编号。整机控制和话单完成后再联调，无事后编造开发顺序。

## 验证证据
先行命令为python -m pytest student_tests/test_boundaries.py -q；基础通过命令为python -m pytest student_tests/test_boundaries.py grading/test_routing.py grading/test_resources.py -q。随后执行python -m src.run_experiment，实得20/20；运行python -m pytest grading student_tests -q，结果保存在evidence/final_tests.txt。测试使用当前工作目录的依赖路径，不要求教师机器使用本地绝对路径。HTTP接口验证另存evidence/http_smoke.json，未宣称人工点击浏览器。原TDD日志和evidence/verification.json作为本地历史快照保留，不据此推定当前云端状态。GitHub首次提交为48c681052816d769dc0dc9df4c54b6a0679b001d，提交分支为SofiaRuby845/experiment04:submission-2025280305。已创建PR #8，云端结果以https://github.com/jwentong/experiment04/pull/8及教师Actions实际记录为准。


## 关键请求与本次补全
原始请求为：“帮我完成这个实验 名字是杨欣 学号是2025280305”。后续请求为“帮我交到github上”。本次用户提供班级“现代交换原理-星期一致理楼L3-714”，要求按教师规范补齐并重新提交。依据这些真实请求，补齐个人信息、模块关系图、逐项验收与实际云端评分证据；保持原TDD开发顺序和日志不变。补全文档后使用 `python -m pytest grading/test_report.py -q` 检查报告结构，再推送原PR #8分支触发重新评分。
