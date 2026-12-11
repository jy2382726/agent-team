# 2026-12-11 web-strike 实例化（自 vibe-methods BMAD 脚手架）

## 【轻卡】三行最小卡
- **目标**：按库 README「BMAD 骑乘流程」模式实例化 web-strike（agent-team 首个真实项目：网页版 CS 类射击游戏、单人模式＋机器人陪玩；库主 2026-12-11 定名并放行建项目）——复制面＝scaffold-bmad/ 六根级文件＋`_bmad-custom-启动集/rules.toml`→`_bmad/custom/`＋scaffold/templates/ 五卡→`templates/`＋库 docs/ 整棵；参数卡 name 与 users_and_core_task、入口占位符填写；按 兼容性契约-BMAD.md I1 以标签钉版安装五模块 31 件至 .claude/skills/（skills-lock.json 入库）；ZCode 接线＝.zcode/skills 目录联接→.claude/skills（不入库）；git init＋提交。库 HEAD＝e7c150a（宪法钉子 v1.34.0；BMad 基线＝v7.2.1／5b9138e610fb5f9d16e302b4be3f5f031f440864）。不做：`bmad setup`（`_bmad/` 脚本层与配置答问归项目首会话）、V10／V15 动态首验（依赖 setup）。
- **影响面与回滚**：写入仅落新建目录 E:\AIProject\web-strike（建前不存在，2026-12-11 实查）；联网动作＝`npx -y skills@1.10.1 add "bmad-code-org/BMAD-METHOD/skills/<模块>#v7.2.1" --skill '*' --agent claude-code -y`（库 README 升级指南第 83 行所载命令原样，五模块各一次）；本机对象＝.zcode/skills 目录联接。方法库 vibe-methods 零写入；agent-team 内写入＝本卡、决策卡、入口、AGENTS.md 参数卡写域行。回滚＝删除 E:\AIProject\web-strike 目录（连同联接）；agent-team 侧按提交回退。
- **验证方式**：①暂存后逐件对库 blob：scaffold-bmad 六根级文件、rules.toml、五卡、docs 14 件共 26 件的 blob 号＝库 e7c150a 同路径 blob 号（`git ls-files -s` 对 `git ls-tree -r`），允许差异仅 AGENTS.md（参数卡 name、users_and_core_task 两字段）与 00-项目入口.md（占位符）两件；②上述 26 件工作副本回车符计数＝0；③`ls .claude/skills/` 恰为 I1 名单 31 个目录（逐名比对，多报缺报皆列），各含 SKILL.md 且有 description 行；④skills-lock.json 31 条 commit 全等 5b9138e610fb5f9d16e302b4be3f5f031f440864、ref 全等 v7.2.1；⑤`.zcode/skills/` 可列出 31 个技能目录（带尾斜杠）；⑥库侧 git status 与建前一致（仅未跟踪件 公众号文案-vibe-methods.md）。

## 完成声明四元组
（待填）

## 例外
无。
