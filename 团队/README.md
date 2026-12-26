# 团队文件装法表

约定与任务书的唯一源头＝本仓库 `团队/`；任何派活说明、目标项目、bot 家目录里的副本都是派生。接入与重装照本表。

## 文件 → 装到哪

| 源（本仓库 `团队/`） | 装到哪 |
|---|---|
| `调度约定.md` 的「身份与铁律（装进 SOUL.md）」节 | 调度 bot 家目录 `SOUL.md`（**整文件替换**为该节正文——新 bot 首轮之后 SOUL.md 是它自写的角色说明，内容不定、可能含与调度职责相抵的句子（2026-12-21 实测），无保留价值；Orca 对 SOUL.md 不强制重写，改了就照改的用。节内开头那行 `>` 引用是给装的人看的分装说明，**不装进 SOUL.md**） |
| `调度约定.md` 的「运行规则（装进 skills/agent-team-dispatch/SKILL.md）」节 | 调度 bot 家目录 `skills/agent-team-dispatch/SKILL.md`（文件头四行在前，该节正文在后——核心约定、自检、家目录里谁放什么三节） |
| `调度约定.md` 的「BMAD 项目增补」「SP 项目增补」两节 | 调度 bot 家目录 `skills/agent-team-dispatch/references/范式增补-BMAD.md`、`范式增补-SP.md`（各为该节正文；调度按项目范式只读对应那一份。2026-12-24 减法：此前两节都装在 SKILL.md 里，SP 项目也要读 BMAD 增补十条） |
| `工人通用条款.md`、`禁止清单.md`、`派活说明格式.md`、`角色任务书/` 整目录 | 调度 bot 家目录 `skills/agent-team-dispatch/references/` 下 |
| `接入材料/settings.permissions.json` | 目标项目 `.claude/settings.json` 的 `permissions` 键（两数组并入，不覆盖项目已有键；拒绝里含「不许编辑项目 `.claude/`」一条，与盖住带全局选项推送写法的 `Bash(git * push*)` 一条，2026-12-25 加） |
| `接入材料/settings.dispatch.json` | 调度 bot 家目录 `.claude/settings.json`（调度自己的免提示规则。**放行**：编排命令；git（`git status`／`diff`／`log`／`show`／`rev-parse`，以及 `git -C <路径>` 的 status／rev-parse／log／diff／merge-base／ls-files，带参数与不带参数两种写法）；Orca 只读查询四条；`date +…`、`sha256sum`、`cut`；读 Orca 工作树；读与写系统临时目录里 `orca-` 开头的抄件（给工人递文件用）。**先问**：git 的写动作（commit、merge、push、checkout、reset 等）、`git branch` 整个子命令与配置执行入口（`-c`、`--config-env`、`--exec-path`、`ext::`），以及借只读子命令写文件的 `--output`。**拒绝**：推送（含 `git -C <路径> push` 等写法）与装卸依赖；编辑 Orca 工作树；编辑调度自己的 `.claude/`；编辑调度自己的约定件（`SOUL.md`、`skills/agent-team-dispatch/`，2026-12-26 加）。2026-12-25 起调度钉「完全访问」——该档下**放行不起作用**，**先问**规则照常命中但 Orca 自动放行、不弹库主（两张都留着给切回「接受编辑」时用），起作用的只有**拒绝**（2026-12-25 实测）；原因与代价见 任务卡/2026-12-25-调度档位改完全访问.md。——2026-12-19 定档检查实证被 Orca 读到，调度命令提示 8→2；2026-12-24 按首个真实需求实测补齐）。**另按项目加两行**（读目标项目一行进放行、不许编辑目标项目一行进拒绝），写法见 `接入步骤.md` 第 5 步；这张清单的边界见 `接入步骤.md`「调度免提示规则的边界」 |

BMAD 防护定制三件（零发现覆盖等）已于 2026-12-20 随库批入库（vibe-methods v1.38.0），实例化时自动落入目标项目 `_bmad/custom/`，本仓库不再保管源文件；接入时按「调度自检」第 2 项核对三件在位。

技能文件 `SKILL.md` 的文件头四行（装时置于运行规则正文之前）：

```
---
name: agent-team-dispatch
description: <一行，说明派活、对账、处理停点、代批权限、自检时必读>
---
```

## 改了源头之后怎么重装

1. 在本仓库改 `团队/` 的源文件并提交。
2. 按上表把改动重新装到对应位置（bot 家目录的 SOUL.md／SKILL.md／references/；目标项目的 `.claude/settings.json`）。调度家目录有两处是**并入、不是覆盖**：`.claude/settings.json` 里按 `接入步骤.md` 第 5 步加的项目专属读规则与拒绝规则（各一行）、`SOUL.md` 首行已填实的项目名——整件覆盖会把它们冲掉（调度又开始弹库主，更会失去「不许写目标项目」的硬拦；身份句退回占位符），装完核一眼这三行还在。
3. 库主在调度聊天说「自检」，核对装后的关键项与源头一致。
