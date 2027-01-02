# Memory

One line per fact, newest first. Longer notes go in memory/<topic>.md.
- 2027-01-02 ticket-jar：库主 2027-01-01 叫停 C3-3 三票试验（票级并行读数已够），BMAD 轨并行粒度拟改 epic 级；conger/epic/三棵票工作树与分支留置不动（assistant 回看取证用），拆项与清理由库主定。
- 2027-01-02 ticket-jar：项目项禁止清单已获库主批准、此后每份派活说明沿用——宪法块改动须库主明示批准、不改 git 历史、BMad 技能源码不改（只走官方扩展点）、钉 v7.2.1（首跑/升级 7.3.0 提示一律不办、照常往下做）、不接远端不推送、付费 API 另报。
- 2027-01-02 ticket-jar：票/epic 工作树没有自己的 venv——全量测试用主检出 E:\AIProject\ticket-jar\.venv\Scripts\python.exe -m pytest、以所在工作树为当前目录；不在任何工作树里跑 uv run/uv sync 新建环境。
- 2027-01-02 ticket-jar：删工作树前先核该树工人进程已退出（按进程名查带 --resume=<会话号> 的 claude.exe）；每次并入后全量测试输出落文件、清树前拷进主检出忽略区，读数逐次读。
- 2027-01-02 ticket-jar：取证时间窗起点＝需求消息在代发台账 record 的 time 字段（已是 UTC，直接给 --start），不拿自己台账里的时间读数代替。
- 2027-01-02 ticket-jar：每份派活说明落盘后读回核验坏码（多余的「4f」之类），有坏码就重写——工人拿到的那份必须干净。

- 2027-01-01 ticket-jar：BMad 票据脚本（tickets.py 等）一律经 `uv run` 调用——项目 venv 缺 pyyaml（uv 自建 PEP 723 临时环境，不碰项目 venv、零残留）。
- 2027-01-01 ticket-jar：rmdir 工作树目录报 Device or resource busy 时，先查账外孤儿 claude.exe——worker-stop/worker-release 对账面已 settled 会话的进程是 processAction=none 停不掉，处置＝移交库主在 Orca 关进程后手删。
