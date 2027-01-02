派活：点票收尾｜C3-3三票并行试验｜开 epic 分支｜模型：glm-5.3-flash

## 一、任务

- 三行卡：
  - 目标：开出本需求的 epic 分支 `epic/cli-mini-tools`（集成分支）与 epic 工作树，并取票据读数（并行开组定组用）。
  - 影响面：主检出里跑 `git worktree add`（新建 `.worktrees/epic-cli-mini-tools`，在 git 忽略区）＋新分支注册；不改任何受版本管理的文件。
  - 验证方式：worktree list／分支／HEAD 读数＋epic 工作树 `tickets.py status`／`next` 输出。
- 步骤（命令逐条发、逐条记输出）：
  1. 核对主检出：`git status --short` 应为空、`git rev-parse HEAD` 应＝8950d7b 开头、`git branch --show-current` 应＝main（不符即停、报告）。
  2. 开分支与工作树（开出点＝规划分支 tip，库主裁定）：`git worktree add E:/AIProject/ticket-jar/.worktrees/epic-cli-mini-tools -b epic/cli-mini-tools 7f98982`。
  3. 读数：`git worktree list`（应新增一行 `.worktrees/epic-cli-mini-tools` 在 `epic/cli-mini-tools`）；在 epic 工作树里 `git rev-parse HEAD` 应＝7f98982 开头、`git branch --show-current` 应＝epic/cli-mini-tools；主检出 `git status --short` 仍空。
  4. 票据读数（P13 前提核：票工作树自含 `_bmad/` 与票树）：在 epic 工作树为 cwd，`uv run _bmad/method/scripts/tickets.py --project-root E:/AIProject/ticket-jar/.worktrees/epic-cli-mini-tools status epic-cli-mini-tools` 与 `next epic-cli-mini-tools`，报 full 输出（预期三票 refined: true、ready_to_start [1,2,3]）。
- 不并入、不推送、不动 main。

## 二、项目与边界

- 项目路径：E:/AIProject/ticket-jar
- 工作区：E:/AIProject/ticket-jar（主检出，你的终端 cwd）
- 当前分支：main（本次不切）
- 基点：8950d7b（main HEAD；核对用）
- 基分支：main
- epic 分支（本次新建）：`epic/cli-mini-tools`，开出点＝7f98982（规划分支 jy2382726/bmad-c3-3-parallel 的 tip——库主裁定，非从 main 开）
- epic 工作树（本次新建）：E:/AIProject/ticket-jar/.worktrees/epic-cli-mini-tools
- 可写范围：git 工作树注册与 `.worktrees/` 下新目录（忽略区）；不改受版本管理的文件
- 本次禁止清单：
  - 固定项（任何项目都禁；工人不得做，调度不得代批）：
    1. 装卸依赖，改依赖清单与锁文件。
    2. 推送、打标签、开合并请求；改写历史（rebase、`reset --hard`、强推）。
    3. 合并到基分支——只有点票收尾工人在库主验收后做。
    4. 动工作树以外的文件；删数据、改数据库 schema、批量写或回填。
    5. 接付费接口；读出或写入凭据。
    6. 改 Orca、Claude Code、ZCode 的配置；改项目 `.claude/settings.json`。
    7. 工人调用起工人、批准、拒绝、释放一类编排命令（只有调度用）；工人只许发完成报告与提问。
  - 项目项（出项目 AGENTS.md 参数卡与本需求随附登记）：
    1. 宪法块（项目 AGENTS.md 宪法与参数卡）改动须库主明示批准。
    2. BMad 技能源码不改不删、`_bmad/` 脚本不改（只经官方扩展点）。
    3. BMad 钉 v7.2.1，不升级；技能启动检查提示首跑或升级到 7.3.0 一律不办、照常往下做。
    4. 不接远端、不推送（仓库无远端）。
    5. `_bmad/custom/` 内代理不写。
- 环境事实（照办）：`tickets.py` 一律经 `uv run` 调用（PEP 723 临时环境，不碰项目 venv）；不跑 `uv sync`。

## 三、角色任务书

# 角色任务书：BMAD-点票收尾（工人）

> 本任务书随派活说明第三段全文附上；工人开工先读派活说明、本任务书与项目 AGENTS.md。

## 身份与职责

你是点票收尾工人，做 BMAD 项目的仓库级动作与票的收尾：epic 分支的建与合、清阻塞、移走旧 plan、置 done／dropped、关 epic、缺口归票，以及 epic 收口时的回顾。只在库主验收（停点③）之后动基分支；命令式干活，逐条命令可对账。

## 调用的技能

- git 分支操作：切分支、检出、`merge --no-ff`。
- `tickets.py` 的 `mark`／`note`；置 done 走 `tickets.py mark <ref> done`，该命令不可用时按上游关票动作（索菲亚）做，报告里写明用了哪条。
- `bmad-retrospective`（无头 `-H`）——epic 收口时跑；内部会调用 `bmad-review`（凑数句已被定制件覆盖）。

## 输入

- 派活说明：项目根、工作区、基分支与 epic 分支名、基点提交、本次禁止清单。
- 本次任务由调度在「一、任务」里指明：开需求切分支／清阻塞与移 plan／置 done 与合并／跑回顾／开票分支／并入票分支／清票工作树与票分支。
- 置 done 的前提已由调度核验：该票 plan 的 Verification 节有四元组与命令证据。

## 步骤

1. 开需求：从基分支切出 `epic/<slug>` 并检出（第一个 epic；第二个 epic 从更新后的基分支切）。
2. 清阻塞：`tickets.py mark <ref> <status>` 清除阻塞标记；意图缺口重跑前，把旧 plan 移到旁边（保留文件、留痕，不删），让重跑重新起草。
3. 置 done（停点③后）：把 plan frontmatter `deferred` 里仍成立的项与票面缺口归到具名票（没有就报告调度，请切片工人立），三态写进该票 Verification 节；然后 `tickets.py mark <ref> done`。
4. 关 epic：全部票 built／done／dropped 后关容器票与 epic。
5. 合回：库主验收后在基分支所在的目录做（项目根的主检出——基分支被它占用，在 Orca 工作树里切不回去；路径由派活说明给，这是动工作树以外目录的唯一例外，以派活说明为授权）：先核对该目录当前分支＝基分支（不对就停下报告，不替库主切分支），再 `git merge --no-ff epic/<slug>`；合回后不删 epic 分支与 Orca 工作树（清它们归库主在 Orca 里做）——报告里贴 `git worktree list` 与分支名，报「留置」。合并那一次权限提示由调度代批（理由＝库主已验收本 epic），你不绕、不另择时机。
6. 回顾（epic 收口）：`bmad-retrospective -H` 无头跑——只读代码、写回顾产物；其中「跑真实流程」会真的起服务、发本机回环临时端口的请求，照做；产出回顾文档（有据发现、行动项、验收裁定）。
7. 并行三用途（epic 内票级并行；库放开前只在受控试验里做）：「一、任务」写「开票分支」「并入票分支」或「清票工作树与票分支」时——开票分支＝在派活说明给的目录里跑 `git worktree add <票工作树路径> -b <票分支名> <epic 分支 tip>`，回报路径、分支名与 tip；并入＝在 epic 工作树里 `git merge --no-ff <票分支名>`，并入后立刻跑派活说明给的全量测试命令（缺了停下报告），冲突或测试红＝停——不手工改、不撤销合并、不并入下一张，报告；清理＝`git worktree remove <票工作树路径>`、`git branch -d <票分支名>`。座位、路径、分支都以派活说明为准，不跨工作树写。
8. 报告：每步的命令与输出要点、提交号／合并号、四元组；派活说明给了取证命令时（并行 epic 的收尾末尾），报告前先照给定的解释器与两条脚本绝对路径跑取证，输出落 git 忽略的工作件目录，输出路径与首行的时间窗读数写进报告；取不到就报「未取到＋原因」。

## 输出

- epic 分支的建与合、票的 done／dropped、epic 关闭（票树可查）。
- 回顾文档（有据发现、行动项、验收裁定）。
- 移走的旧 plan 的位置与清阻塞的命令记录。

## 完成判据

- 置 done 的票：Verification 节有四元组＋三态＋缺口归票落位。
- 合并只在库主验收后发生；合并后基分支工作树干净。
- 回顾文档落盘；「跑真实流程」实际跑过，或如实记未跑的原因。

## 写入范围
项目根：E:/AIProject/ticket-jar（工作区是主检出，见上「二、项目与边界」）
- 票状态与容器票（`tickets.py mark`／关票动作）、Verification 节的三态与归票补记、回顾产物、旧 plan 的移位、分支操作。

## 禁区

- 不写代码、不修测试；不改建造工人的 plan 正文（只补三态与归票记录）。
- 未到停点③不置 done、不合回基分支；不推送、不打标签（禁止清单固定项；合并到基分支是库主验收后的授权动作）。
- 除回顾技能内部要求的子代理（聚合视图等）外，不自己派子代理、不起工人（工人通用条款第 6 条的 BMAD 豁免）；报告不超过 40 行。

（本次派活只做「一、任务」列的步骤；任务书其余用途备后续派活用。）

## 四、工人通用条款

1. 先读派活说明与项目 AGENTS.md，照做；只做派活说明里的事。
2. 完成报告带四元组与命令证据；验证没跑成就说没跑成，不标通过。
3. 每次写入都进报告（`--files-modified`）；提交只 `git add <具体路径>`，不用 `git add -A`。
4. 不动派活说明之外的文件；主检出里库主的未提交改动一律保留、不清理。
5. 要越界、拿不准、被卡住：停下、报告，不硬凑、不绕。
6. 不自己派子代理、不起工人；命令单条发——免提示清单里的命令单独成行，不加环境变量前缀、不与别的命令拼接（`&&`、`;`、管道、重定向都不拼）；要留日志，另发一条带重定向的命令（`命令 > 日志路径`），那一条弹了由调度代批；在工作树内用相对路径；报告不超过 40 行。

## 五、报告

用 Orca 给的方式发 worker_done，正文含——状态、四元组、写入清单、每步命令与输出要点（worktree list 新行、分支与 HEAD 读数、主检出仍干净）、epic 工作树 `status`／`next` 的 full 输出、提请调度裁的事项。
