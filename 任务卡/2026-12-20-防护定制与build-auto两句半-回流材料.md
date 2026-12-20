# 回流材料：防护定制入库＋build-auto「两句半」——一个库批（2026-12-20 交库主）

> 用法：库主整卡带去 vibe-methods 会话立批；agent-team 本项目不写方法库（AGENTS.md 参数卡 prohibited）。每件带一手证据，证据权威位在本仓库（指针见各件）。

## 批件一：三条防护定制范本入库（范本＋生效位置＋重验范围）

- **范本**：本仓库 `团队/BMAD定制/` 三件——`bmad-build-auto.toml`（零发现覆盖＋review=thorough）、`bmad-build.toml`（交互版零发现覆盖）、`bmad-review.toml`（adversarial 零发现覆盖、内联 lens-adversarial 全文写法）。每件文件头注明「临时保管位，库批落地即删、改引库 scaffold」。
- **入库形态建议**：库 scaffold-bmad 实例化时自动落入实例 `_bmad/custom/`（生效位置不变——BMad 只从目标项目自己的 `_bmad/custom/` 读，兼容性契约-BMAD I5）。
- **一手证据**：
  1. 解析层：三件 `resolve_customization.py --check` 各 exit=0、`"ok":true`、warnings 空（2026-12-19 重跑，日志 /tmp/check-bmad-*.log；任务卡/2026-12-19-task-jar冒烟项目实例化.md ⑨ 同款命令）。
  2. 实效层（建造审查）：六票两轮审查四镜裁定累计 225 条、补丁组全修、零凑数（调度台账 61–105 行；各票 plan Review Triage Log）。
  3. 实效层（回顾代码审查）：`bmad-retrospective -H` 内联调用 `bmad-review` 三镜（adversarial／edge-case-hunter／verification-gap）出 18 条真实发现、无 blocking（task-jar `_bmad-output/epic-todo-app/epic-todo-app-retrospective.md` 47 行）——证明 review 件的内联覆盖写法可用。
  4. 防线正面实证：B10 补考 deny 硬拦（本仓库计划 Task 6 声明，2026-12-20）。

## 批件二：`bmad-build-auto`「两句半」（库治理缺口处置入库）

- **半句一（意图批准权威）**：票树经库主批准即意图批准（停点①）；被点名的地基票另在计划就绪处呈报一次（实测注：本次停点未触发——根因与修法见 agent-team 回看卡二.3 与计划 Task 5 表二 B6 行，B6 改判「机制成立待实测」）。〔2026-12-20 库批落地后勘误：原「见批件四」为笔误，批件四是重验清单、与本注无关〕
- **半句二＋半（置 done 落位）**：四元组由建造工人写进票 plan 的 Verification 节（随代码提交）→ 调度核验 → 库主验收（停点③）后由点票收尾工人 `tickets.py mark` 置 done。实测全链走通（提交 5bc57f6：六票 mark done，Verification 节带置 done 收口补记三态＋归票）。
- **例外登记（随批入库，四要素）**：规则＝BMAD 契约四节两句对 `bmad-build-auto` 标「不适用」、无替代条文；理由＝库主裁定先测 BMAD（决策卡已决事项 19）；风险＝团队层写法与库条文日后不一致；补偿＝无人值守四项随派活说明＋缺口归票与三态照建＋补做触发器已兑现（本冒烟即补做证据）。
- **Plan Change Log 首行票型依据**：按库 v1.11.0 记「不适用」。

## 批件三：库升级清单第 3 步改口径

- 现行：库 README「BMAD 完整链升级」第 3 步将实例 `_bmad/custom/` 下 `bmad-build.toml`、`bmad-build-auto.toml` 当旧启动集残留一次删除。
- 改法：该步加排除句——防护定制三件不删（批件一入库后由库实例化自带）；`bmad-review.toml` 同列保护。
- 一手证据＝风险案例：本冒烟项目若在库批前执行库升级清单第 3 步，三件防护会被无声删除（设计稿「三条防护·归宿」节预判；本次冒烟未执行该步——冒烟脚本载明库批前不执行）。

## 批件四：重验清单范围（上游 BMad 升级时）

- 三件覆盖各跑 `resolve_customization.py --skill <技能根> --project-root <项目根> --check` 无错＋`--key workflow.thorough_lenses`（build、build-auto）／`--key workflow.lenses`（review）解析结果：被替换条目含新句、不含旧句（凑数句）。
- 实测基线：本冒烟即一次全量重验的活样（⑨＋实效层两读数）。

## 批件五（随批建议）：库治理缺口「执行记录卡」例外正式化

- BMAD 契约三节「一票一卡」对 `bmad-build-auto` 票不建执行记录卡，其承载内容（验证轮次、失败片段）由 plan 的 Verification 节与 Review Triage Log 承载（上游自带座位）；调度台账逐票记「已核」补位。实测＝本次六票全部按此运转，库侧「一票一卡」读数缺口以台账行补偿。

## 库批之外、同场可裁的两件（task-jar 回顾提议，无头待裁）

- 回顾行动项 AI-1..6 与 DR-1..2（task-jar `_bmad-output/epic-todo-app/epic-todo-app-retrospective.md` 86 行起）——task-jar 层，是否立票修理由库主在 task-jar 侧定，与本库批无关，一并呈知。

## 批准与执行记录（2026-12-20）

库批已落地：vibe-methods v1.38.0（HEAD 732fc91，本批 14 笔提交未推送），三件范本入库于 scaffold-bmad/_bmad/custom/（正文与抄录源逐字节一致、头注改库版）、两句半落 流程契约-BMAD 四节末「bmad-build-auto 票的治理」条（原「不适用/如需治理另批」两句改指针句）、执行记录卡例外随条文登记、兼容性契约-BMAD 增 I15/I16 与 V17/V18、README 升级清单第 3 步加同名件判别与删前备份句。独立审查四发现（重要 1＋轻微 3）全处置，库侧完成声明四元组见其会话记录。本卡使命完成；agent-team 侧 团队/BMAD定制/ 临时保管位同日删除（触发器＝库批落地）。
