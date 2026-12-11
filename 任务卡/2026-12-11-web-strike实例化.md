# 2026-12-11 web-strike 实例化（自 vibe-methods BMAD 脚手架）

## 【轻卡】三行最小卡
- **目标**：按库 README「BMAD 骑乘流程」模式实例化 web-strike（agent-team 首个真实项目：网页版 CS 类射击游戏、单人模式＋机器人陪玩；库主 2026-12-11 定名并放行建项目）——复制面＝scaffold-bmad/ 六根级文件＋`_bmad-custom-启动集/rules.toml`→`_bmad/custom/`＋scaffold/templates/ 五卡→`templates/`＋库 docs/ 整棵；参数卡 name 与 users_and_core_task、入口占位符填写；按 兼容性契约-BMAD.md I1 以标签钉版安装五模块 31 件至 .claude/skills/（skills-lock.json 入库）；ZCode 接线＝.zcode/skills 目录联接→.claude/skills（不入库）；git init＋提交。库 HEAD＝e7c150a（宪法钉子 v1.34.0；BMad 基线＝v7.2.1／5b9138e610fb5f9d16e302b4be3f5f031f440864）。不做：`bmad setup`（`_bmad/` 脚本层与配置答问归项目首会话）、V10／V15 动态首验（依赖 setup）。
- **影响面与回滚**：写入仅落新建目录 E:\AIProject\web-strike（建前不存在，2026-12-11 实查）；联网动作＝`npx -y skills@1.10.1 add "bmad-code-org/BMAD-METHOD/skills/<模块>#v7.2.1" --skill '*' --agent claude-code -y`（库 README 升级指南第 83 行所载命令原样，五模块各一次）；本机对象＝.zcode/skills 目录联接。方法库 vibe-methods 零写入；agent-team 内写入＝本卡、决策卡、入口、AGENTS.md 参数卡写域行。回滚＝删除 E:\AIProject\web-strike 目录（连同联接）；agent-team 侧按提交回退。
- **验证方式**：①暂存后逐件对库 blob：scaffold-bmad 六根级文件、rules.toml、五卡、docs 14 件共 26 件的 blob 号＝库 e7c150a 同路径 blob 号（`git ls-files -s` 对 `git ls-tree -r`），允许差异仅 AGENTS.md（参数卡 name、users_and_core_task 两字段）与 00-项目入口.md（占位符）两件；②上述 26 件工作副本回车符计数＝0；③`ls .claude/skills/` 恰为 I1 名单 31 个目录（逐名比对，多报缺报皆列），各含 SKILL.md 且有 description 行；④skills-lock.json 31 条 commit 全等 5b9138e610fb5f9d16e302b4be3f5f031f440864、ref 全等 v7.2.1；⑤`.zcode/skills/` 可列出 31 个技能目录（带尾斜杠）；⑥库侧 git status 与建前一致（仅未跟踪件 公众号文案-vibe-methods.md）。

## 完成声明四元组
- 主张：web-strike 已按库 README「BMAD 骑乘流程」模式实例化；验证方式①–⑥全部通过；`bmad setup` 与 V10／V15 未做（按目标节留归项目首会话）。
- 直接证据：①暂存 26 件逐件对库 e7c150a blob 号全等（same=26 diff=0；首提交 e45c7e8 仅含该 26 件＋.gitignore）；②26 件工作副本回车符总数＝0、.gitignore＝0，填占位符后 AGENTS.md／00-项目入口.md 各 0；③`ls .claude/skills/` 31 个目录，与 I1 名单对称差＝0，逐名核 SKILL.md 与 description 行 MISSING/NO-DESC＝0；④skills-lock.json 31 条记录 commit 全等 5b9138e610fb5f9d16e302b4be3f5f031f440864、ref 全等 v7.2.1（core-tools 同源重装后复核同值）；⑤`.zcode/skills` 目录联接建成，其下 31 个目录；⑥库侧 `git status --short` 1 行（未跟踪件 公众号文案-vibe-methods.md），HEAD＝e7c150a。提交：e45c7e8（脚手架）、c702970（技能 571 件＋skills-lock.json＋占位符填写）；已跟踪 599 件，未提交 0，分支 master。
- 覆盖范围：复制面 26 件＋.gitignore＋BMad 技能 571 件＋skills-lock.json＋ZCode 技能联接（不入库）；agent-team 侧本卡、决策卡、入口、AGENTS.md 参数卡两行。
- 未验证项与新发现：①`bmad setup` 未做——`_bmad/` 脚本层与配置答问归 web-strike 首会话，V10／V15 动态首验随之未跑；V2–V9、V11–V14、V16 是上游 SHA 的文本性质，沿用库 v7.2.1 重验记录，未在实例内重读。②安装器安全扫描：skills@1.10.1 内置 Snyk 扫描（扫描日 2026-12-04～08）对 8／31 件报 FAIL（CRITICAL 7＝bmad、bmad-facilitate、bmad-party-mode、bmad-agent-po、bmad-build、bmad-code-review、bmad-walkthrough；HIGH 1＝bmad-qa-generate-e2e-tests），WARN 23 件；八件 FAIL 的要点为 2026-12-11 主会话逐页读取结果页所得，全文见 web-strike/00-项目入口.md 观察池 1；库证据归档对此零记载；接受与否待库主裁。③安装件行尾＝CRLF（索引与工作副本 571 件均含回车符；上游原文件为 LF——子代理直下载的同标签 bmad SKILL.md 回车符 0）；扩展名分布 md 399／toml 94／py 66／csv 10／json 1／html 1，无 .sh；对 `uv run` 脚本与薄壳渲染的影响未验证。④ZCode 会话内能否发现这 31 个技能未验证（归首会话）。⑤core-tools 首次安装日志未存盘，扫描段取自同源同标签重跑。⑥上游仓库不在本机，安装件未逐件对上游标签 blob；钉版判据取锁文件 commit／ref（库基线行比对法②）。

## 例外
无。
