# 2026-12-27 session-meter 同步至方法库 v1.42.0（轻卡：两件整件覆盖，经库主当次授权破例写入）

## 【轻卡】三行最小卡
- **目标**：把方法库 v1.42.0（终审时点补句批；库 HEAD `86df47f`）同步进 session-meter 的 SP 轨——此前＝库 v1.41.0 态（流程契约「版本：」行 v1.39.0，差流程契约与计划模板两件；入口原待办 3）。库主 2026-12-27 原话「你先同步一下session-meter需要同步的更新吧，包括agent-team和vibe-methods的更新。同步完成后我再开始推进场一。」＝当次授权（宪法 R4；决策卡.md 已决事项 52）。时点＝二阶段场一（session-meter `--sort`，非计划通道）开工之前——v1.42.0 补的是全分支终审的时点，非计划通道也有终审一棒，带着旧版跑、读数与条文对不上时说不清是不是版本差。
- **影响面与回滚**：写入仅 session-meter 两件＝`流程契约.md`（版本行 v1.39.0→v1.42.0；座位表「审查」行与两模式段各补终审时点括注）、`templates/计划模板.md`（收尾任务标题下补说明行）；合计 4 增 3 删。写入面之外经核不需动＝库 README 第 1 步另两件（兼容性契约、设计稿检查单）与库逐字节相同；docs/ 全树、AGENTS.md 三块、入口页脚与库一致（机检 20 项本来就过）；agent-team 侧三样与 session-meter 逐件相同＝工人侧权限规则（放行 16／拒绝 22，同序）、SP 技能（80 件 blob 号全同）、调度 bot 家目录受管 20 件与装后清单逐件相同（`团队/` 自 `b95de5c` 起无改动）。回滚＝在 session-meter `git revert 7f63a5b`。不变＝宪法块、`团队/`、调度家目录、session-meter 入口（它的「库版本钉子」行只指向宪法版本行，不写 SP 轨版本）。
- **验证方式**：①`tools/sync-verify.py <session-meter> <库根> d5c8b4c 流程契约.md,templates/计划模板.md` 先红后绿；②全量测试（自带解释器、关缓存、不写字节码）；③`git status --short --ignored` 前后逐字节相同；④提交后两件 blob 号＝库 HEAD 同名 blob；⑤写前复查没有工人在主检出（`orca worktree ps --json`：聊天与仓库 inactive、工人全 done）。

## 过程记录
- 2026-12-27（库主授权后）：只读盘点——库 HEAD `86df47f`、库根与 `scaffold-sp/` 四件同文、库工作树只余库主自有未跟踪件（「团队并发」批尚未落库）；agent-team 四件 SP 规则件与库 `scaffold-sp/` 逐字节相同（本身已是 v1.42.0）；session-meter＝`main` @ `d5c8b4c`、工作区净（忽略项五个：`.pytest_cache/`、`.venv/`、`.zcode/skills/`、两处 `__pycache__/`）、只有主检出。
- RED（未同步；基点 `d5c8b4c`、预期清单两件）：`SUMMARY pass=20 fail=6`——红的恰为两整件、版本行、两条 v1.42.0 断言、预期清单；其余 20 项（docs 全树、AGENTS.md 三块与参数卡、入口页脚与「superpowers 版本」行、v1.40.0／v1.41.0 断言）本来就过。报错行 0。
- 写入：`sm-sync142-apply.py`（中止点在写入之前——库根与 `scaffold-sp/` 同文、零回车符、目标在位都核过才动手）字节拷贝两件：`流程契约.md` 9904→10186 字节、`templates/计划模板.md` 5596→5750 字节。
- GREEN（提交前）：`SUMMARY pass=26 fail=0`、PASS 行 26、报错行 0；全量测试 `89 passed in 8.38s`；`git diff --stat` 恰两件 4 增 3 删。
- 写前复查一处变化：Orca 桌面应用在本会话首次查看时（约 20:57）未运行，写入前复查时已在运行（运行时元数据 21:01 起）——补查 `orca worktree ps --json`：调度聊天 inactive、session-meter 仓库 inactive、工人全 done，确认没有人在主检出里干活后才提交。
- 提交：session-meter `main` @ `7f63a5b`（只带两个路径，说明经 `-F` 文件）。提交后 `git status --short` 空；`git status --short --ignored` 与写前逐字节相同；复跑机检 `pass=26 fail=0`、与提交前日志逐字节相同；两件 blob 号＝库 `86df47f` 同名 blob（`a3f38542…`、`10bb42a9…`）。
- 独立审查免做：两件文本的逐字节拷贝＋确定性机检先红后绿、红形恰为预判（宪法总纲取舍一；v1.41.0、v1.42.0 两批同款理由，库主可否决）。
- 日志（git 忽略）：`.superpowers/sdd/2026-12-27-二阶段-B1与场一/verify/` 下的 `sm-sync142-red.txt`、`sm-sync142-green.txt`、`sm-sync142-green-post.txt`、`sm-sync-before-status.txt`、`sm-sync-after-status.txt`、`sm-sync142-commit-msg.txt`、`bot-home-fp.txt`、`skills-session-meter.txt`、`skills-agent-team.txt`；脚本 `sm-sync142-apply.py`、`sm-settings-compare.py`。

## 完成声明四元组
- **主张**：session-meter 的 SP 轨已与方法库 v1.42.0 一致（流程契约版本行钉 v1.42.0、终审时点括注两处与计划模板收尾说明行在位），合入该项目 `main`（提交 `7f63a5b`）；agent-team 侧没有需要落到 session-meter 的更新；agent-team 本身与库 v1.42.0 一致。
- **证据**：RED `SUMMARY pass=20 fail=6` → GREEN `SUMMARY pass=26 fail=0`（提交前后两轮、日志逐字节相同）；全量测试 89 passed；前后忽略项集合相同；两件 blob 号与库 HEAD 相同；提交 `7f63a5b`。逐字抄录见「过程记录」。
- **覆盖范围**：库 README「SP 流程模式升级」第 1 步四件＋docs 全树＋第 2、6 步（AGENTS.md 三块、入口页脚——机检覆盖，无动作）；agent-team → session-meter 的三样（工人侧权限规则、SP 技能、调度 bot 家目录）。未动＝第 3、5 步（superpowers 7.0.2 基线未变；`.zcode/skills` 联接在位）。
- **未验证项**：①终审时点括注的条文实效——由场一的终审环节自然读数，不另设观察池条目；②「团队并发」批落库后 agent-team 与 session-meter 都要再同步一次（那次多半动流程契约座位表），届时另行取授权。

## 例外
- 三行最小卡没有在动工前落成文件。规则＝宪法边界「非平凡修改动工前若无任务卡，先建三行最小卡」；理由＝三行内容在动工前已在聊天里定死（目标与理由、影响面＝红态读数唯一确定的两件、回滚＝revert 一笔、验证五项）并经库主当次授权，两件是字节拷贝；风险＝低（写前复查、脚本中止点在写入之前）；补偿＝红绿两轮日志与本卡同批留痕。
