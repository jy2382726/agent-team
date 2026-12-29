# 任务卡：agent-team 接入团队（第二个真实项目）——2026-12-29

授权＝库主 2026-12-29「好的那 ② agent-team 接入我授权给你做」（看过 assistant 的三类清单之后；覆盖第 6 步的规则条文批准、登记项目、装约定）。**命令行做不了的两处仍由库主在界面点**：建 bot（`orca bot create --offer` 只向 owner 发提案卡片、owner 按下「Create bot」才建，且带不了绑定项目）与 bot 设置里的档位、巡视（`orca bot set` 只管智能体／模型／推理档与「怎么工作」）。接入步骤＝`团队/接入步骤.md`；是路线卡第四节 B2「场二＝第二个项目」的前置，也是门槛 2（团队不是只在一个项目上灵）的入场券。

## 三行最小卡

- 目标：把 agent-team 按接入步骤六步接入，得到一个绑定本项目、装好主干预约定的调度 bot（名字 `agent-team-调度`），首个聊天过自检与定档检查四项。
- 影响面：本仓库新增 `.claude/settings.json`（工人侧规则，对本仓库所有 Claude Code 会话生效；对 ZCode 会话生不生效没验过）；Orca 新增项目登记一条、新 bot 一个；新 bot 的家目录（装约定——库主本次授权）。不动 `团队/`。回滚＝`git revert` 设置件那一笔；Orca 侧在界面移除项目登记与 bot（命令行没有 remove）。
- 验证方式：设置件与源头逐字节相同；`orca repo list` 列出 agent-team；装机后 `sp-bot-pack.py verify` 全绿、受管件清单逐件相同、装后设置件恰多项目两行；首个聊天的自检与定档检查读数取自会话记录的 `permissionDecision`。

## 过程记录

- **前提核对（2026-12-29，只读）**：根目录 AGENTS.md（含参数卡）、流程契约.md、`.claude/skills/` 15 件、`.gitignore` 含 `.superpowers/`、`.gitattributes` 带 `* text=auto eol=lf`——五项都在；差两样是接入时才落的 `.claude/settings.json`（本卡第 6 步）与 `tests/`（场二自己做）。**Orca 命令行自报 1.4.326**（记录里上一次读数是 1.4.321；桌面应用是否已重启到该版本没核——上一回是命令行先换新、应用隔了两天才重启）。
- **第 6 步（库主本次授权）**：`.claude/settings.json` 新建＝`团队/接入材料/settings.permissions.json` 逐字节拷贝（1220 字节，sha256 前 16 位 a8cb3f8f064250f1；allow 16／deny 23）。提交 `f6191ef`。
- **第 1 步（库主本次授权）**：`orca repo add --path E:\AIProject\agent-team --json` → ok；repo id `be9907b4-68a0-4731-b339-d89ba096ca30`，displayName `agent-team`，kind git，远端识别为 `github.com/jy2382726/agent-team`；`orca repo list` 现列 session-meter 与 agent-team 两条（回执 `.superpowers/sdd/2026-12-27-二阶段-B1与场一/verify/at-orca-repo-add.txt`）。
- **第 2–4 步（库主在界面做；待完成）**：新建调度 bot——智能体 Claude、模型 glm-5.3、绑定 agent-team、名字 `agent-team-调度`；bot 设置里关「巡视」；bot 设置的「权限」控件钉「完全访问」（不是聊天窗口里的档位选择器）；顺手核全局两开关——「允许协调者批准工作者权限」开着、工作者嵌套层数上限 1（2026-12-19 设过，应不用重设）。命令行的边界（读 `orca bot --help`、`orca bot create --help`、`orca bot set --help`）：建 bot 只能发提案卡片、由 owner 按下才建且带不了绑定项目；`orca bot set` 没有档位与巡视。
- **第 5 步（assistant 做，库主本次授权；等 bot 建好）**：先 `ls ~/.orca/bots/` 核家目录名（session-meter 那个 bot 显示名带「-调度」、目录却是 `~/.orca/bots/session-meter/`）→ `python -X utf8 -I tools/sp-bot-pack.py stage E:/AIProject/agent-team <打包目录>` → `install <打包目录> <家目录> "Edit(//e/AIProject/agent-team/**)"` → 装后在该家目录的 `.claude/settings.json` 放行清单里加项目读规则一行 `Read(//e/AIProject/agent-team/**)`（接入步骤第 5 步；打包脚本只自动加拒绝那一行）→ `verify` 全绿、受管 20 件清单。SOUL.md 首行项目名由调度自填（决策卡.md 已决事项 27②）。
- **首个聊天（待）**：库主在 Orca 新开一个调度聊天，第一条消息带名字（如「agent-team 接入：自检」）、说「自检」；再贴定档检查四项——台词现稿 `.superpowers/sdd/2026-12-27-二阶段-B1与场一/verify/b2-send-02-pincheck.txt`，其中 4b、4d 两处的家目录路径按显示名猜的、待核后据实改。读数要从 `~/.claude/projects/` 下新 bot 目录对应的那个项目目录取（session-meter 的是 `C--Users-jy238--orca-bots-session-meter`），需库主授权只读。
