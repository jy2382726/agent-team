# tools/：本项目的验证与装机脚本

2026-12-27 从 git 忽略的计划目录搬进入库（任务卡/2026-12-27-工具脚本入库.md）。这些是 agent-team 自己的工具，不是团队定义——团队仍是文本，在 `团队/`；改 `团队/` 的规矩见 `团队/README.md`「条文怎么改」。

## 整套机检（动 `团队/` 之后必跑）

```
bash tools/sp-suite.sh <仓库根绝对路径> <标签> [调度 bot 家目录]
```

- 依次跑下面「每次动 `团队/` 都要跑的」八项，再跑一轮 `tools/tests` 的单元测试（`unittests` 行，见「回看工具的测试与代发工具」一节）；第三个参数给了，加一轮 `sp-bot-pack.py verify`（家目录必须已装过与 `<仓库根>` 源头一致的件）。
- 每项打一行 `exit=… 报错行=… SUMMARY pass=… fail=…`，有 FAIL 再列头 14 行。判绿看三项都要对：`exit=0`、`报错行=0`、`fail=0`。
- 输出（日志 `suite-<标签>-<名字>.log`、打包目录 `suite-<标签>-stage/`、装机边界测试的临时家目录 `fullaccess-packtest*/`）默认落 `<仓库根>/.superpowers/sdd/tools-out/`（git 忽略）；要换位置设环境变量 `OUT_DIR`。不落在脚本旁边——脚本在库里，落旁边会弄脏工作区。
- 两个前提写在脚本里：方法库路径默认 `E:/AIProject/vibe-methods`（有的检查要拿库原文比对）；各项的基点提交（`db8441a`、`b8bb67e`、`39a7487`、`486261f`）必须在本仓库历史里取得到。
- 传目录一律用绝对路径——有的脚本会先切到仓库根。

## 装机（把 `团队/` 装进调度 bot 家目录）

```
python -X utf8 -I tools/sp-bot-pack.py stage   <仓库根> <打包目录>
python -X utf8 -I tools/sp-bot-pack.py install <打包目录> <家目录> [项目专属拒绝规则]
python -X utf8 -I tools/sp-bot-pack.py verify  <仓库根> <家目录>
```

`install` 的第一个参数是 `stage` 那一步产出的打包目录，不是仓库根。打包目录给 git 忽略路径（整套机检用的是 `<仓库根>/.superpowers/sdd/tools-out/suite-<标签>-stage/`）。

装法的唯一出处是 `团队/README.md` 装法表；接入新项目的步骤见 `团队/接入步骤.md`。**每次装机都要库主当次授权。** 装机脚本的边界测试：`python -X utf8 -I tools/fullaccess-pack-tests.py <仓库根> <输出目录>`（输出目录给 git 忽略路径，别给 `tools/`）。

## 各件一览

**每次动 `团队/` 都要跑的（9 件）**

| 文件 | 干什么 | 单独跑 |
|---|---|---|
| `sp-suite.sh` | 运行器，见上 | — |
| `sp-fullaccess-verify.sh` | 权限规则的匹配探针（该放行的放行、该拦的拦）＋ 团队文本的若干钉 | `<仓库根> <基点> <库根>` |
| `sp-s3retro-verify.sh` | S3 回看批钉下的句子：权限规则、工人通用条款、README、接入步骤、装机脚本说明 | `<仓库根> <tools 目录>` |
| `sp-s1-verify.sh` | 任务书、派活说明格式、接入步骤、README | `<仓库根> <基点>` |
| `sp-flowcut-verify.sh` | 三处流程减法与装法表 | `<仓库根> <基点> <tools 目录>` |
| `sp-layering-verify.sh` | 条文分层后的瘦身检查：铁律哈希、条目编号在位、两张流程骨架的条目数 | `<仓库根> <基点>` |
| `sp-bot-pack.py` | 装机脚本（打包、安装、装后核对） | 见上 |
| `fullaccess-pack-tests.py` | 装机脚本的边界测试 | 见上 |
| `readme-verify.py` | README 里写的件数、份数、条数与实际一致 | `<仓库根>` |

**回看与同步用的小工具（6 件；哪件会写文件写在各行）**

| 文件 | 干什么 | 参数 |
|---|---|---|
| `run2-retro.py` | 回看取证：从会话记录数出派工、代批、库主介入、各棒耗时（只读会话记录，写一个输出文件；输出首行 `# window start=… until=…` 逐字写明时间窗） | `--start <UTC ISO，必填> [--until <UTC ISO；不传＝启动时刻>] --home <调度家目录> --wt <需求工作树> --main <目标项目主检出> [--ledger <台账>] <输出文件> <调度记录.jsonl> [工人会话目录…]` |
| `cost-tally.py` | 按会话记录汇总 token 与响应数（只读；传目录时汇总目录下全部 `.jsonl` 并逐份列一行；输出首行 `# window start=…或none until=…` 写明时间窗，只计窗内记录） | `[--start <UTC ISO；不传＝不限起始>] [--until <UTC ISO；不传＝启动时刻>] <会话记录.jsonl \| 项目目录> […]` |
| `home-fp-check.py` | 核对调度家目录的受管文件与清单逐件相同（只读） | `<清单> <家目录>` |
| `sync-verify.py` | 同步方法库新版本前核对差异（只读） | `<仓库根> <库根> <基点> [期望清单，逗号分隔]` |
| `sync-apply.py` | v1.39.0 那次同步的套用脚本，**会写**工作树里的五个文件；下次同步照它的做法另写，不直接重跑 | `<工作树> <库根>` |
| `retro-fix-quotes.py` | 一次性修复件（2026-12-22 修两份验证脚本里的反引号，已修完），**会写回**目标文件；目标之一 `sp-t2-verify.sh` 已退役，**不要对 `tools/` 跑**；文件末尾那段「双引号内含未转义反引号」的检查可复用 | `<目录>` |

## 回看工具的测试与代发工具

**测试怎么跑、怎么判绿**

```
python -X utf8 -I -B -m unittest discover -s tools/tests -p "test_*.py"
```

- 从仓库根跑，只用标准库 unittest；`-B` 不省——不带会在 `tools/tests/` 落 `__pycache__/`，`.gitignore` 不忽略它。整套机检的 `unittests` 行是同一条命令，发现目录换成绝对路径。
- 判绿看两样：末尾有 `OK`，且 `Ran N tests` 的 N 不是 0——零测试时它照样退出 0 并打 `OK`。`unittests` 行同理：那一行没有 `SUMMARY`，`exit=0`、`报错行=0` 之外，还要看 `suite-<标签>-unittests.log` 里的这两样。

四个测试文件钉的是什么（都是子进程黑盒：合成输入内联在测试文件里，临时文件走 `tempfile`、测试自清；四件合计 26 例）：

| 测试文件 | 钉的是什么 |
|---|---|
| `tools/tests/test_run2_retro.py` | `run2-retro.py` 的现行为：起始时间窗内的响应与 token、派工对照表、权限判定、编辑类工具写入位置、工人合计；库主台词与代发台账的配对；不给台账时按段落判；`--start`/`--until`/`--home`/`--wt`/`--main` 参数形态（缺必填旗标退非零、旧位置形态拒收）与输出首行时间窗、窗界含两端（五例）。**工人参数是会话目录**（每个目录取其下全部 `*.jsonl`），不是单个记录文件——上面那张表 run2-retro 一行写的「工人会话记录」应读作「工人会话目录」 |
| `tools/tests/test_cost_tally.py` | `cost-tally.py` 的现行为：同一 message id 的多行只算一次（取后一行）、坏行跳过、传目录时按修改时间逐份列一行；`--start`/`--until` 时间窗（窗界含两端）与输出首行（三例） |
| `tools/tests/test_watch_chat.py` | `watch-chat.py`：五类退出原因各一例、读取失败的四种给法与连续六次才退、源程序不存在算读取失败、输出文件的目录不存在开跑前退 5、无参数退 5。用假轮询源，不调真 Orca |
| `tools/tests/test_send_log.py` | `send-log.py`：三态流转、按最新一条 `record` 判、按内容认不按路径认、用法错退 3、台账行损坏报错带行号、没 `record` 不给补回执、读不了的台词文件不记 |

**watch-chat.py：只读盯场**

```
python -X utf8 -I tools/watch-chat.py <orca_session_id> <输出文件> [--source-cmd CMD] [--idle-min N] [--max-min M] [--every S] [--turn-min T]
```

轮询 `orca agent read`，认「最后一条 assistant 发言的内容指纹」变了没有——变了且本轮已结束（`state != working`）就退出，把新发言写进输出文件。不发话、不写任何仓库。

| 选项 | 默认值 | 管什么 |
|---|---|---|
| `--source-cmd` | `orca agent read {sid} --limit 80 --json` | 轮询源。一条命令串，由工具自己按 shell 规则拆分：路径用双引号包住或改正斜杠；`{sid}` 会换成会话号 |
| `--idle-min` | `45` | 闲置时限（分钟） |
| `--max-min` | `180` | 最长时限（分钟） |
| `--every` | `30` | 轮询间隔（秒） |
| `--turn-min` | `25` | 长回合上限（分钟） |

| 退出码 | 原因 | 条件 |
|---|---|---|
| 0 | NEW_SPEECH | 指纹变了，且本轮已结束（`state != working`） |
| 1 | IDLE | 开跑超过 `--idle-min` |
| 2 | MAX_TIME | 开跑超过 `--max-min` |
| 3 | LONG_TURN | 指纹变了但还在 `working`，这样持续超过 `--turn-min` |
| 4 | READ_FAILED | 连续六次读取失败，成功一次就清零。命令起不来、退出码非 0、输出不是合法 JSON、JSON 不是对象、`ok` 不为真，都算一次读取失败 |
| 5 | 用法错 | 参数不对，或输出文件的目录不存在（开跑前就退，不进入轮询） |

- 每轮按次序判：先看指纹（新发言、长回合），再判最长时限，最后判闲置。闲置与最长时限都从开跑那一刻算起，不按最后一次变化算——默认值下先到期的是闲置。
- 开跑时 stdout 打一行 `baseline fp=… state=…`，退出时打 `SUMMARY reason=… elapsed=…s`。输出文件首行是 `REASON=<原因>  elapsed=<秒>s  state=<状态>  fp=<指纹>`（指纹＝发言内容的 sha256 前 16 位），空一行后列末 8 条发言（`【角色】正文`，每条最多 3000 字）。
- 两句提醒：原件（主检出忽略目录里的旧件）五类原因都退 0，新件的 0 只表示盯到新发言，别的退出码别照老习惯当成功；工具自己崩溃带栈退出时是 1、与 IDLE 同码，判读先看输出文件首行有没有 `REASON=`。
- 每次盯场用新的输出文件（或开跑前删掉旧的）：沿用旧文件时，崩溃（带栈退出 1）不会改写旧文件，首行仍是上次的 REASON=，会被误读成上次的退出原因。
- 已知限制：读取命令挂住时三道时限都不触发（读取没设超时），要人工结束进程。

**send-log.py：代发台账（先记后发）**

```
python -X utf8 -I tools/send-log.py record  --log <台账.jsonl> --chat <聊天> <台词文件>
python -X utf8 -I tools/send-log.py receipt --log <台账.jsonl> (<台词文件> | --sha256 <64 位>)
python -X utf8 -I tools/send-log.py check   --log <台账.jsonl> (<台词文件> | --sha256 <64 位>)
```

- **先记后发**：发出之前先 `record`，发完再补 `receipt`——中途中断时才能凭台账分清哪条发没发过。`record` 与 `receipt` 记上各退 0。
- `receipt` 与 `check` 认一条台词，靠台词文件或 `--sha256`（64 位全文指纹，大小写不敏感），二选一。
- **指纹口径**：台词文件按 UTF-8 读入（去 BOM、行尾统一成 LF）后全文的 sha256；台账存 64 位全文值，stdout 显示前 16 位。按内容认、不按路径认——同样的话换个文件名、换成 CRLF 行尾还是同一条，台词改了一个字就是另一条。
- **台账只追加**：`--log` 指定的 JSONL 文件，UTF-8、LF、一行一个 JSON 对象，不存在就建，不改不删旧行；`record` 与 `receipt` 各追加一行，`check` 只读。`check` 按该指纹最新一条 `record` 及其后的首条 `receipt` 判——同一台词重发就再 `record` 一次，上一次的回执不沿用；`receipt` 每调用一次追加一行，重复补不改变 `check` 的结论。

| `check` 的 stdout | 退出码 | 意思 |
|---|---|---|
| `sent fp=… record=<时间> receipt=<时间>` | 0 | 有回执＝发过 |
| `unconfirmed fp=… record=<时间>` | 2 | 有记录无回执＝记了未确认发 |
| `none fp=…` | 1 | 无记录 |

- **3＝出错**：stdout 为空，stderr 一行说明——用法错（含台词文件与 `--sha256` 都给或都不给、`--sha256` 不是 64 位十六进制）、台词文件读不到或不是 UTF-8、台账读不懂或有损坏行（报错带行号，不当成「无记录」）、没 `record` 就补 `receipt`（台账不追加）。用法错不退 argparse 默认的 2——2 已让给「记了未确认发」。
- **中断后重跑前先 `check`**：退出 2 的先人工看聊天确认发没发，再补 `receipt` 或重发。
- **`--log` 给绝对路径**：相对路径跟着发命令时所在的目录走，换个目录跑就是另一份台账。`check` 遇到台账文件不存在，答的也是 `none fp=…`、退 1——与「有台账但没这条」同答，不作区分（计划所定）；所以答 `none` 不一定是没发过，也可能是台账路径指错了。

**夹具与运行数据**：四个测试文件里的合成输入都是登记过的测试夹具，登记在仓库根 `mock台账.md`，长期不接真。代发台账（`send-log.py --log` 指的文件）与盯场输出文件（`watch-chat.py <输出文件>`）是运行数据，由调用方放 git 忽略路径，`tools/` 里不放。

## 不在这里的

- 种入反证的种子 8 件（`*-seed.py`）仍留在原目录 `.superpowers/sdd/2026-12-20-SP适配包-任务书与SP冒烟-计划/verify/`，和检查脚本配对用；搬完后要跑得先改里面的脚本路径（其中 3 份的运行表还挂着已退役的 `sp-t2-verify.sh`、5 条原文已陈旧——交接卡「残留」有登记）。
- 各批的证据件、退役脚本（`retired/`）、早期日志（`early-logs-2026-12-21/`）与清理记录（`cleanup-2026-12-26/`）同在那个原目录；记录里按旧路径提到脚本的地方，以本目录为准。
