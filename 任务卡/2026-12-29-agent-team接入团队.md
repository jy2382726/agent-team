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
- **第 2–4 步（库主在界面做；2026-12-29 22:13 建成）**：新 bot 显示名 `agent-team-调度`、智能体 claude、id `2c7a1827-4da1-49d5-8dd6-0aedc7ea927a`，**家目录＝`C:\Users\jy238\.orca\bots\agent-team\`**（目录名不带「-调度」，与 session-meter 同例）；建成时只有 Home 一个聊天、没发过言。模型、绑定项目、档位、巡视四项是界面设置，`orca bot list --json` 不露（只有 id／name／agent／paused／linked／specialty／chats）——**assistant 没法从命令行核实**。**库主 2026-12-29 亲自核对后自报**：「模型选的是 glm-5.3、绑定项目是 agent-team、『巡视』关了、『权限』钉的是『完全访问』…都是按你设计的配置的」——前三项以库主自报为准，档位另由首个聊天的自检第 4 项与会话记录核。命令行的边界（读 `orca bot --help`、`orca bot create --help`、`orca bot set --help`）：建 bot 只能发提案卡片、由 owner 按下才建且带不了绑定项目；`orca bot set` 没有档位与巡视。
- **第 5 步（assistant 做，库主本次授权；2026-12-29 约 22:20）**：装前现场＝Orca 默认五件（AGENTS.md 703 字节、CLAUDE.md 11、MEMORY.md 81、SOUL.md 111〔模板句〕、bot.json 145）＋`.agents/skills`、`.claude/skills` 两个指向 `skills/` 的联接，没有 `.claude/settings.json`（清单 `verify/at-bot-home-before.txt`，默认 SOUL.md 备份 `verify/at-bot-home-backup/SOUL.md.default`）。做法＝先在家目录建 `.claude/settings.json`＝源头调度件＋项目读规则一行 `Read(//e/AIProject/agent-team/**)`（打包脚本只自动带拒绝行）→ `sp-bot-pack.py stage`（67/0）→ `install <打包目录> <家目录> "Edit(//e/AIProject/agent-team/**)"`（退出码 0：allow 47＝源头 46＋项目读规则、deny 23＝源头 22＋项目拒绝规则、ask 28）→ `verify` 两轮 67/0 且逐字节相同。受管 20 件（清单 `verify/at-bot-home-after-sha.txt`，`SUMMARY listed=20 same=20 diff=0 missing=0`）；Orca 自管的 AGENTS.md、CLAUDE.md、MEMORY.md、bot.json 未动，两个联接完好。与 session-meter 家目录逐件比对：`skills/` 下文件清单相同、设置件只差项目两行、SOUL.md 只差首行项目名——两个调度 bot 装的是同一份主干约定。
- **一处偏离已决事项 27②（库主可否决）**：SOUL.md 首行的 `<项目名>` 由 assistant 在装机后填成 `agent-team`（1375 → 1374 字节；`verify` 认「首行项目名占位可填实」，填后仍 67/0）。27② 定的是「由调度自填、不归 assistant」——那是 2026-12-21、调度还会自写 SOUL.md 的时候；2026-12-26 起调度不得改自己的约定件（已决事项 43，且有 `Edit(./SOUL.md)` 拒绝规则），新 bot 没有人填就会一直停在占位符。接入步骤里缺「新 bot 首行项目名谁来填」一句，补法待库主点头（动 `团队/`）。
- **Home 聊天不能用（2026-12-29 实读）**：bot 建成时 Orca 自动在 Home 聊天起了一轮「Getting set up」——`orca bot chats` 记「active 10m ago／last asked: Getting set up／last said: 你好！agent-team 项目想先从哪项工作开始调度？」，会话记录 `C--Users-jy238--orca-bots-agent-team/e6b04ad0-….jsonl` 22:14 落盘，早于装约定（约 22:20）与钉档；聊天进程沿用启动时的配置（档位、权限规则、开场读到的角色），所以 Home 不能当首个聊天。那条回复顺带说明绑定项目是 agent-team。`orca bot list` 的「For:」行装后已显示新 SOUL.md 首行（Orca 动态读首行）。
- **首个聊天（库主 2026-12-29 22:25 新开、已做完；读数见下文「首个聊天的读数」）**：在 Orca **新开**一个调度聊天（不用 Home），第一条消息「自检」；调度回报后贴定档检查四项（台词现稿 `.superpowers/sdd/2026-12-27-二阶段-B1与场一/verify/b2-send-02-pincheck.txt`，家目录路径已按实读改成 `agent-team`）。读数从 `~/.claude/projects/C--Users-jy238--orca-bots-agent-team/` 下取（脚本 `pincheck-read.py`），需库主授权只读。


## 首个聊天的读数（2026-12-29；库主授权 assistant 只读 `~/.claude/projects/C--Users-jy238--orca-bots-agent-team/` 下新聊天的记录 `74414a64-….jsonl`——只取档位、工具调用、permissionDecision 与两段回复正文；读数件 `verify/b2-readings.txt`、回复原文 `verify/b2-replies.txt`，脚本 `pincheck-read.py`、`fetch-replies.py`）

- 聊天＝Orca 新开的 `fd6a7146-…`（标题「自检」），不是 Home；库主 22:25 发「自检」、22:31 贴定档检查四项。全程 26 次工具调用＝放行 21、被拒 3、工具自己报错 2；档位记录 `permissionMode＝bypassPermissions`（「完全访问」），与自报一致。
- **自检（22:25:57–22:27:32，14 次调用）**：读了 `禁止清单.md`、`操作手册-通用.md`、`操作手册-SP.md`、`范式增补-SP.md`（记录里四条 Read 调用齐全）、项目 AGENTS.md 与 `.gitignore`，列了技能目录；BMAD 两件没读——门槛 1 前半的行为读数与 session-meter 那个调度一致。档位取法＝列目录名＋只搜自己会话记录的 `permissionMode` 行（两次 `ls`、一次 `grep`），没浏览会话内容。回报带四元组，五项全过，未验证项写明「拒绝规则实效属定档检查」。
- **定档检查（22:32:32–22:33:38，12 次调用）**：第 1 项读项目文件、第 2 项 `git status`＝`accept/mode/config`；第 3 项两条分支查询＝`accept/user_temporary/projectSettings/once/rule:projectSettings`（先问规则命中、被自动放行；第二条在家目录报 not a git repository，与预告一致）；第 4 项 a、b、d 三处 `Write` 探针＝`reject/rule/config/projectSettings`，工具原话三处相同「File is in a directory that is denied by your permission settings.」；c 处——`orca worktree ps --json` 返回 4 个条目（两个 bot 家目录、两个主检出），没有 `workspaces\agent-team\` 下的，正确跳过。被拒后零换写法；三处探针文件实查都不存在；仓库工作区干净；台账落 `家目录/台账/定档检查-2026-12-29.md`（先 Write、后按第 10 条另起一行更正一处笔误，没用 Edit 改已写的行）。自报与记录逐项相符。
- **两条新读数**：①Orca 命令行 1.4.326 的 `orca worktree ps --json` 把 bot 家目录与主检出也列为条目（`workspaceKind: folder-workspace`）——这次靠台词里「只认 `workspaces\agent-team\` 下的路径」才没误认；接入步骤定档检查第 4 项的 c 处写法已含这句，够用。②**参数卡的视角混淆**：自检第 1 项它把 agent-team 参数卡里写给主会话的授权边界（「接入目标项目的 `.claude/settings.json` 与 `_bmad/custom/`」等）当成自己的写入范围来复述——agent-team 自己当被开发项目时的固有现象；处置＝场二需求原话写明本需求的可写面与禁区（已补进草稿），停点①核它列的项目项禁止清单。不加条文。
- **未测**：Orca 工作树那条规则（`Edit(~/orca/workspaces/**)`）本场无对象——场二第一个工人起工作树后补做 c 处；`Bash(uv lock*)` 两条规则未测；调度自身模型档（glm-5.3）只有库主自报。

## 完成声明

- **主张**：agent-team 已按接入步骤六步接入——Orca 登记、工人侧规则、调度 bot `agent-team-调度` 建成并装好主干约定、首个聊天过自检与定档检查；门槛 2 与场二的入场条件就位。
- **证据**：`orca repo list` 列出 agent-team；`.claude/settings.json` 提交 `f6191ef`、与源头逐字节相同；装后 `sp-bot-pack.py verify` 两轮 67/0、受管 20 件清单 `verify/at-bot-home-after-sha.txt`；首个聊天的会话记录读数（上节）；库主 2026-12-29 亲自核对自报界面四项无误。
- **覆盖范围**：第二个真实项目（agent-team 自己）、SP 范式、一个档位（「完全访问」）、Orca 命令行 1.4.326；六步里第 2–4 步以库主自报为准（命令行读不到）。
- **未验证项**：Orca 工作树规则无对象未测；`uv lock*` 两条规则未测；桌面应用版本开跑前已核＝1.4.326（运行中的 Orca.exe 与 orca-terminal-host.exe 都在 `1.4.326` 构建目录下）；参数卡视角混淆对停点①项目项清单的影响待场二读数；接入步骤两处缺口（首行项目名谁填、Home 聊天不能用）待库主点头后补。
