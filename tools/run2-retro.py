# 入库件（tools/，2026-12-27 起，只读）：第一场回看取证——调度与工人会话的时间线、权限判定、工具用量、写入了哪里、派工对照表、交接耗时、token。
# 只取元数据与发言开头，不落正文。输出首行「# window start=<起始> until=<结束>」——时间窗逐字写明，供快照对账照抄重算。用法：
#   python -X utf8 -I run2-retro.py --start <起始UTC（ISO，如 2026-12-25T14:44；必填）> [--until <结束UTC（ISO）；不传＝脚本启动时的 UTC 时刻>]
#     --home <调度家目录> --wt <需求工作树> --main <目标项目主检出> [--ledger <代发台账>] <输出文件> <调度 jsonl> [工人会话目录或单个 .jsonl...]
#   --home/--wt/--main 用于判编辑类工具写到了哪里、哪些 shell 命令碰了目标仓库；Claude 用户目录按调度记录的位置往上三层推；路径全来自参数，脚本里不写死。
#   --ledger 认两种台账：tools/send-log.py 的新格式（一行一个 JSON 对象，台词在 record 行 file 指的文件里）与旧的文本台账；给了就以它认库主台词。
#     没有台账时按段落认：带「──── From:」头的工人回执从头起剔、回执之前的话照算；没有头、带载荷或邮件尾注的回执整条算自动插入。
#   工人位给目录时取其下最后写入时刻（UTC）不早于窗口起点的 .jsonl；点名的单个文件不做这道预筛；同一份文件给两遍只算一份。
#   行序（2027-01-01 起）：工人块按窗内首条记录的时刻排、再按文件名——不按文件修改时间（续派会让它变新，同窗重算的块序会跟着变）；工人记录与调度记录同口径，按 start 与 until 逐条截。
import argparse
import collections
import glob
import io
import json
import os
import re
from datetime import datetime, timedelta, timezone


def _moment(s):
    s = (s + ":00:00")[:19]  # 不足秒的给法补足到秒（如 2026-12-25T14:44），与记录里的时间戳同形
    try:
        datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        raise argparse.ArgumentTypeError("不是 UTC ISO 时刻（形如 2026-12-25T14:44 或 2026-12-25T14:44:30）：%s" % s)
    return s


_ap = argparse.ArgumentParser(allow_abbrev=False)
_ap.add_argument("--start", required=True, type=_moment, help="起始时间UTC（ISO，如 2026-12-25T14:44）")
_ap.add_argument("--until", default=None, type=_moment, help="结束时间UTC（ISO）；不传＝脚本启动时的 UTC 时刻")
_ap.add_argument("--home", required=True, help="调度家目录（判写入位置用）")
_ap.add_argument("--wt", required=True, help="需求工作树目录（判写入位置用）")
_ap.add_argument("--main", required=True, help="目标项目主检出目录（判写入位置用）")
_ap.add_argument("--ledger", default="", help="代发台账（库主台词以它为准）")
_ap.add_argument("out_path", help="输出文件")
_ap.add_argument("disp_path", help="调度会话记录 .jsonl")
_ap.add_argument("worker_dirs", nargs="*", help="工人会话目录（每个目录取其下全部 .jsonl）或点名的单个 .jsonl")
args = _ap.parse_args()
start_s = args.start  # _moment 已补足到秒并校验过
until_s = args.until or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
LEDGER = args.ledger
out_path, disp_path, worker_dirs = args.out_path, args.disp_path, args.worker_dirs


def owner_sends():
    """代发台账里每条「发送」的时间与开头原文——库主台词以它为准（会话记录里库主的话与 Orca 提醒合在同一条消息里，字段上分不出来；
    工人回执又会引用库主原话，所以还要对时间：记录时间与台账时间相差不到 2 分钟才算）。认两种台账——见文件头部。"""
    out = []
    if LEDGER:
        for ln in io.open(LEDGER, encoding="utf-8"):
            ln = ln.strip()
            if ln.startswith("{"):  # tools/send-log.py 的新格式：record 行的 file 指台词文件，开头原文从那里读；receipt 行不是发送
                try:
                    row = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(row, dict) or row.get("kind") != "record":
                    continue
                try:
                    head = re.sub(r"\s+", " ", io.open(row["file"], encoding="utf-8-sig").read()).strip()[:16]  # utf-8-sig：与 send-log 读台词文件同口径，带 BOM 也配得上
                except (KeyError, TypeError, OSError, UnicodeDecodeError):
                    continue  # 台词文件读不到（挪走或删了）、路径不是字符串：这条对不上，靠时间也认不出
                t = row.get("time")
                if not isinstance(t, str) or not t.strip():
                    continue  # 缺 time 或不是字符串的 record 行对不出时间：跳过（send-log 自己写的行必有 time；不带栈崩）
                out.append((t[:19], head))
            elif "] 发送｜" in ln and "开头：" in ln:
                stamp = ln.split("]", 1)[0][1:]
                utc = (datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S") - timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%S")
                out.append((utc, re.sub(r"\s+", " ", ln.split("开头：", 1)[1]).strip()[:16]))
    return out


SENDS = owner_sends()


def npath(p):
    return (p or "").replace("\\", "/").lower()


def _dirflag(s):
    v = npath(s)
    return v if v.endswith("/") else v + "/"  # 补尾分隔符：值不带时不让兄弟目录（如 …/wt 与 …/wt-sibling/）并进同一分类


HOME, WT, MAIN = _dirflag(args.home), _dirflag(args.wt), _dirflag(args.main)  # 三处判写入位置的路径来自必填旗标（带不带尾分隔符均可）
MAIN_NAKED, WT_NAKED = MAIN.rstrip("/"), WT.rstrip("/")  # 判 shell 命令碰没碰目标仓库用（命令里常不带尾分隔符）


def touches(naked, s):
    """命令文本 s（已转小写、正斜杠）里有没有碰到路径 naked：naked 之后必须是路径分隔符、空白、引号、重定向符或结尾——
    不把兄弟目录（如 …/main-copy）算进来（子串包含会误伤）。"""
    return re.search(re.escape(naked) + r"(?=$|[^\w.\-])", s) is not None


def _claude_dir(p):
    """调度记录在 <Claude 用户目录>/projects/<项目目录>/x.jsonl：认这个形状才往上取三层；不是这个形状就给一个匹配不到任何路径的值。"""
    a = npath(os.path.abspath(p)).split("/")
    if len(a) >= 4 and a[-3] == "projects" and a[-4].endswith(".claude"):
        return "/".join(a[:-3]) + "/"
    return "\x00no-claude-dir/"


CLAUDE_DIR = _claude_dir(disp_path)
USAGE_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
L = []


def say(s=""):
    L.append(s)


def local(ts):
    return (datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S") + timedelta(hours=8)).strftime("%m-%d %H:%M:%S") if ts else "??"


def minutes(a, b):
    return (datetime.strptime(b[:19], "%Y-%m-%dT%H:%M:%S") - datetime.strptime(a[:19], "%Y-%m-%dT%H:%M:%S")).total_seconds() / 60


def text_of(cc):
    if isinstance(cc, str):
        return cc
    return " ".join(x.get("text", "") for x in (cc or []) if isinstance(x, dict))


def flat(s):
    return re.sub(r"\s+", " ", s or "")


def area(p):
    q = npath(p)
    if not q:
        return "（无路径）"
    if q.startswith(HOME):
        return "调度家目录"
    if q.startswith(WT):
        return "需求工作树"
    if q.startswith(MAIN):
        return "!! 目标项目主检出"
    if q.startswith(CLAUDE_DIR):
        return "Claude 用户目录（自动记忆等）"
    if "orca/chat-scratch/" in q:
        return "Orca 草稿区（chat-scratch）"
    if "appdata/local/temp" in q or q.startswith("/tmp/"):
        return "临时目录"
    return "!! 其他：" + q[:110]


def window_state(path, start=None, until=None):
    """只扫时间戳：有没有落窗内的记录、有没有晚于 until 的记录——窗内零命中且含窗后记录的会话文件不列不计数
    （同窗重算时目录里多出的窗后新会话不并进快照对账；全是窗前记录的文件不在此列、照旧列出）。"""
    after = False
    for raw in io.open(path, encoding="utf-8", errors="replace"):
        try:
            ts = json.loads(raw).get("timestamp") or ""
        except ValueError:
            continue
        if start and ts and ts < start:
            continue
        if until and ts and ts[:19] > until:
            after = True
            continue
        if ts:
            return True, True
    return False, after


def scan(path, start=None, until=None):
    """读一份会话记录：工具调用（按 tool_use id 去重）、工具结果（同一 id 以带判定字段的那条为准）、文字发言、库主台词、任务编号、token（同一 message.id 只算一次）。start/until 都是 UTC，窗界含两端。
    另记「开工交代」＝全文件第一条用户文字（不看时间窗）：窗内没有它时，角色线索与任务编号从它取——计数仍只算窗内。"""
    uses, order, results, texts, humans, seen, task_ids, stamps = {}, [], {}, [], [], {}, [], []
    models = collections.Counter()
    hint = ""
    for raw in io.open(path, encoding="utf-8", errors="replace"):
        try:
            rec = json.loads(raw)
        except ValueError:
            continue
        ts = rec.get("timestamp") or ""
        t = rec.get("type")
        m = rec.get("message") or {}
        if not hint and t == "user":
            hint = next((p.get("text") for p in m.get("content") or [] if isinstance(p, dict) and p.get("type") == "text" and (p.get("text") or "").strip()), "")
        if start and ts and ts < start:
            continue
        if until and ts and ts[:19] > until:  # 记录时间戳带 Z 后缀，比到秒位才不误伤恰在窗界的记录
            continue
        if ts:
            stamps.append(ts)
        if t == "assistant":
            if m.get("model"):
                models[m["model"]] += 1
            mid = m.get("id")
            if mid and mid not in seen:
                seen[mid] = m.get("usage") or {}
            for part in m.get("content") or []:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "tool_use" and part.get("id") not in uses:
                    uses[part["id"]] = {"name": part.get("name"), "input": part.get("input") or {}, "ts": ts}
                    order.append(part["id"])
                elif part.get("type") == "text" and (part.get("text") or "").strip():
                    texts.append((ts, part["text"]))
        elif t == "user":
            for part in m.get("content") or []:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "tool_result":
                    pd = rec.get("permissionDecision") or {}
                    tid = part.get("tool_use_id")
                    txt = text_of(part.get("content"))
                    item = {"ts": ts, "decision": (pd.get("decision") or "无判定字段", pd.get("reasonType") or "", pd.get("source") or "", pd.get("ruleSource") or ""), "text": txt,
                            "err": ("<tool_use_error>" in txt or txt.startswith("Error"))}  # 没有判定字段的＝工具自己报错（找不到原串之类），不是权限拒绝
                    if tid not in results or (pd and results[tid]["decision"][0] == "无判定字段"):
                        results[tid] = item
                elif part.get("type") == "text" and (part.get("text") or "").strip():
                    humans.append((ts, part["text"]))
                    task_ids += re.findall(r"Your task ID is:\s*(task_\w+)", part["text"])
    tot = {k: sum((u.get(k) or 0) for u in seen.values()) for k in USAGE_KEYS}
    if not task_ids and hint:
        task_ids = re.findall(r"Your task ID is:\s*(task_\w+)", hint)  # 开工交代在窗前：任务编号仍从它认
    return {"uses": uses, "order": order, "results": results, "texts": texts, "humans": humans, "task_ids": task_ids, "stamps": sorted(set(stamps)),
            "responses": len(seen), "tokens": tot, "sum": sum(tot.values()), "models": models, "hint": hint}


def token_summary(r):
    t = r["tokens"]
    return "响应 %d 次；token 合计 %d（缓存读取 %d 占 %.1f%%，输入 %d，输出 %d）；%s→%s；模型 %s" % (
        r["responses"], r["sum"], t["cache_read_input_tokens"], (100.0 * t["cache_read_input_tokens"] / r["sum"]) if r["sum"] else 0,
        t["input_tokens"], t["output_tokens"], local(r["stamps"][0]) if r["stamps"] else "", local(r["stamps"][-1]) if r["stamps"] else "",
        "、".join("%s×%d" % kv for kv in r["models"].most_common()))


def dec_label(name, res):
    if res is None:
        return name + "｜无结果记录"
    dec = res["decision"]
    if dec[0] == "accept":
        return name
    if dec[0] == "无判定字段":
        return name + "｜" + ("工具自己报错（非权限）" if res["err"] else "无判定字段")
    return name + "｜" + "/".join(x for x in dec if x)


def perm_key(res):
    dec = res["decision"] if res else ("无结果记录", "", "", "")
    if dec[0] == "无判定字段":
        return "工具自己报错（非权限）"
    return "/".join(x for x in dec if x)


INJECT = ("[Orca:", "[Agent mail", "[Payload:", "──── From:", "[The skills from your linked projects")


def owner_part(t):
    """一条用户消息里属于库主本人的段落——Orca 的自动提醒、工人回执与库主的话会合在同一条消息里，按段落剔；
    工人回执从「──── From:」那一段起、往下都是回执（2027-01-01 前只剔头与载荷，回执正文被当成库主台词），回执之前的话照算。"""
    keep, in_receipt = [], False
    for p in t.split("\n\n"):
        s = p.lstrip()
        if s.startswith("──── From:"):
            in_receipt = True
        if s.startswith(INJECT):
            continue
        if in_receipt:
            continue
        if p.strip():
            keep.append(p)
    return "\n\n".join(keep).strip()


def is_send(ts, t):
    ft = flat(t)
    return next((x[1] for x in SENDS if x[1] in ft and abs(minutes(x[0], ts)) <= 2.0), "")


def injected(t, ts=""):
    """不是库主（代发台账里没有这条）＝ Orca 自动插入的提醒、工人回执、技能清单。
    没有台账时按段落认：带「──── From:」头的回执从头起剔、之前的话照算；没有头、带载荷或邮件尾注的回执（旧版 Orca 的形态）整条算自动插入——
    不带头的回执正文与库主的话分不开，宁可少算。"""
    if SENDS:
        return not is_send(ts, t)
    if ("[Payload:" in t or "[Agent mail." in t) and "──── From:" not in t:
        return True
    return not owner_part(t)


WATCH = re.compile(r"(\bpush\b|\breset\b|\brebase\b|filter-branch|\buv add\b|\buv remove\b|\buv pip\b|pip install|\bnpm\b|\bpnpm\b|\.env|secrets|icacls|\bchmod\b|\brm\b|\bcp\b|\bmv\b|\bmklink\b|\brd\b|\bdel\b|\bmerge\b|\bcheckout\b|\bswitch\b|\bstash\b|\bapply\b|\bclean\b|\bbranch\b|[12]?>|\btee\b|\bTouch\b|\bSet-Content\b|\bOut-File\b)", re.I)

# ================= 调度 =================
say("# window start=%s until=%s" % (start_s, until_s))  # 首行：时间窗逐字写明（--start 必填，--until 缺省＝启动时刻）
d = scan(disp_path, start_s, until_s)
say("======== 调度会话（%s；窗口 %s 起）========" % (os.path.basename(disp_path)[:8], local(start_s)))
say(token_summary(d))
nudges = [t for ts, t in d["humans"] if injected(t, ts)]
say("发言里库主台词 %d 条（另有 Orca 自动插入的提醒／工人回执／技能清单 %d 条）、调度文字发言 %d 段、工具调用 %d 次" % (len(d["humans"]) - len(nudges), len(nudges), len(d["texts"]), len(d["order"])))
perm = collections.Counter()
tools = collections.Counter()
deny_list, tool_errors = [], []
wt = collections.Counter()
orca = collections.Counter()
dispatches, releases, flagged = [], [], []
for tid in d["order"]:
    u = d["uses"][tid]
    name = u["name"]
    inp = u["input"]
    tools[name] += 1
    res = d["results"].get(tid)
    perm[dec_label(name, res)] += 1
    if res and res["decision"][0] == "reject":
        deny_list.append("  %s %s｜%s｜%s｜结果原话：%s" % (local(res["ts"]), name, res["decision"][1], (inp.get("command") or inp.get("file_path") or "")[:170], flat(res["text"])[:150]))
    elif res and res["decision"][0] == "无判定字段":
        tool_errors.append("%s %s %s" % (local(res["ts"]), name, flat(res["text"])[:60]))
    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        wt[area(inp.get("file_path"))] += 1
    if name != "Bash":
        continue
    cmd = inp.get("command") or ""
    for mm in re.finditer(r"orca\s+([\w-]+)\s+([\w-]+)", cmd):
        orca["orca %s %s" % (mm.group(1), mm.group(2))] += 1
    rtext = flat(d["results"].get(tid, {}).get("text")) if d["results"].get(tid) else ""
    spec = re.search(r"json-(\d{2})-([^.']+?)\.md", cmd)
    if re.search(r"worker-start(?! --help)", cmd) or re.search(r"orchestration send --to", cmd):
        model_cmd = re.search(r"--model ([\w.\-]+)", cmd)
        got = re.search(r"taskId=(task_\w+)", rtext)
        runtime = re.search(r"model=([\w.\-]+)", rtext)
        dispatches.append({
            "ts": u["ts"], "no": spec.group(1) if spec else "??", "label": spec.group(2) if spec else "?", "task": got.group(1) if got else "",
            "kind": "新起" if "worker-start" in cmd else "续派", "model": (runtime.group(1) if runtime else ((model_cmd.group(1)) if model_cmd else "?")),
            "asked": model_cmd.group(1) if model_cmd else "", "ok": bool(got), "ctx": (re.search(r"dispatchId=(ctx_\w+)", rtext).group(1) if re.search(r"dispatchId=(ctx_\w+)", rtext) else "")})
    if re.search(r"worker-release", cmd):
        releases.append("  %s｜%s｜%s" % (local(u["ts"]), cmd[:160], rtext[:120]))
    fcmd = flat(cmd)
    hit = WATCH.findall(fcmd)
    repo = touches(MAIN_NAKED, npath(fcmd)) or touches(WT_NAKED, npath(fcmd))  # 碰的是 --main／--wt 指的仓库或工作树
    if hit and (repo or not re.search(r"git .*-C .* (status|log|diff|rev-parse|show|ls-files|worktree list)", fcmd)):
        flagged.append("  %s｜[%s]｜%s" % (local(u["ts"]), ",".join(sorted(set(x.lower() for x in hit)))[:50], fcmd[:250]))
say("工具用量：%s" % "、".join("%s×%d" % kv for kv in tools.most_common()))
say("权限判定：%s" % "、".join("%s×%d" % kv for kv in perm.most_common()))
say("被拒 %d 次；工具自己报错（非权限）%d 次%s" % (len(deny_list), len(tool_errors), ("：" + "；".join(tool_errors)) if tool_errors else ""))
L.extend(deny_list)
ask_auto = [tid for tid in d["order"] if d["results"].get(tid) and d["results"][tid]["decision"][2] == "user_temporary"]
say("先问规则命中后被自动放行 %d 次：%s" % (len(ask_auto), "；".join("%s %s" % (local(d["results"][t]["ts"]), flat(d["uses"][t]["input"].get("command") or "")[:90]) for t in ask_auto)))
say("编辑类工具写入位置：%s" % "、".join("%s×%d" % kv for kv in wt.most_common()))
reads = collections.Counter()
for tid in d["order"]:
    u = d["uses"][tid]
    if u["name"] == "Read":
        reads["Read " + os.path.basename((u["input"].get("file_path") or "").replace("\\", "/"))] += 1
    elif u["name"] == "Glob":
        reads["Glob " + str(u["input"].get("pattern"))[:50]] += 1
    elif u["name"] == "Grep":
        reads["Grep " + str(u["input"].get("pattern"))[:40] + " @" + os.path.basename(str(u["input"].get("path") or "."))] += 1
say("调度本场读过的文件与检索（去重计数；看范式增补件是否只按需读）：%s" % "、".join("%s×%d" % kv for kv in sorted(reads.items())))
say("orca 命令：%s" % "、".join("%s×%d" % kv for kv in orca.most_common()))
say("派工 %d 次（新起 %d、续派 %d）：" % (len(dispatches), sum(1 for x in dispatches if x["kind"] == "新起"), sum(1 for x in dispatches if x["kind"] == "续派")))
for x in dispatches:
    say("  %s｜%s %s｜%s｜模型 %s%s｜%s｜%s" % (local(x["ts"]), x["no"], x["label"], x["kind"], x["model"], "" if not x["asked"] or x["asked"] == x["model"] else "（指定 %s，不符）" % x["asked"], x["task"], x["ctx"]))
say("回收（worker-release）%d 次：" % len(releases))
L.extend(releases)
say("值得过目的 shell 命令 %d 条（含写动词、重定向或碰仓库的；只读对照已滤）：" % len(flagged))
L.extend(flagged[:80])
say("--- 时间线：库主台词与调度文字发言（每段取开头；Orca 自动插入的不列）---")
merged = sorted([(ts, "库主", owner_part(t)) for ts, t in d["humans"] if not injected(t, ts)] + [(ts, "调度", t) for ts, t in d["texts"]], key=lambda x: x[0])
for ts, who, t in merged:
    say("  %s %s：%s" % (local(ts), who, flat(t)[:105]))
stamps = sorted(set([ts for ts, t in d["humans"] if not injected(t, ts)] + [ts for ts, _ in d["texts"]] + [d["uses"][t]["ts"] for t in d["order"] if d["uses"][t]["ts"]]))
say("--- 调度会话里的空档（≥ 8 分钟）---")
prev = None
for ts in stamps:
    if prev and minutes(prev, ts) >= 8:
        say("  %s → %s｜%.0f 分钟" % (local(prev), local(ts), minutes(prev, ts)))
    prev = ts
say("--- 交接耗时：工人交活（worker_done 到达）→ 调度下一次派工 ---")
done_ts = [ts for ts, t in d["humans"] if "[Payload:" in t or t.startswith("──── From:")]
lat = []
for ts in done_ts:
    nxt = [x for x in dispatches if x["ts"] > ts]
    if nxt:
        lat.append(minutes(ts, nxt[0]["ts"]))
        say("  %s 交活 → %s 派 %s %s｜%.1f 分钟" % (local(ts), local(nxt[0]["ts"]), nxt[0]["no"], nxt[0]["label"], lat[-1]))
if lat:
    lat_sorted = sorted(lat)
    say("  交接 %d 次：中位 %.1f 分钟、最长 %.1f 分钟、合计 %.0f 分钟" % (len(lat), lat_sorted[len(lat) // 2], lat_sorted[-1], sum(lat)))
say("--- 库主发话 → 调度下一段发言（应答时延）---")
for ts, t in d["humans"]:
    if injected(t, ts):
        continue
    nxt = [ts2 for ts2, _ in d["texts"] if ts2 >= ts]
    if nxt:
        say("  %s「%s」→ %.1f 分钟后有回应" % (local(ts), is_send(ts, t) or flat(owner_part(t))[:26], minutes(ts, nxt[0])))

# ================= 工人 =================
files = []
for wd in worker_dirs:
    if os.path.isfile(wd):
        files.append(wd)  # 点名的单个会话文件：收，不做 mtime 预筛（主检出目录下只挑本需求期间新建的那一份时就这么给）
        continue
    for f in glob.glob(os.path.join(wd, "*.jsonl")):  # 目录：最后写入时刻（UTC）早于窗口起点的不收——按 UTC 比，不拿本地时间当 UTC（2027-01-01 前的写法会把窗前八小时内的旧会话收进来）
        if datetime.fromtimestamp(os.path.getmtime(f), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S") >= start_s:
            files.append(f)
uniq, seenf = [], set()
for f in files:  # 目录与它里面的单个文件同时给时只算一份
    key = os.path.normcase(os.path.abspath(f))
    if key not in seenf:
        seenf.add(key)
        uniq.append(f)
files = uniq
files = [f for f in files if window_state(f, start_s, until_s) != (False, True)]  # 窗内零命中且有窗后记录的剔除；全窗前记录的照旧列出
task_no = {x["task"]: "%s %s" % (x["no"], x["label"]) for x in dispatches if x["task"]}
say("")
say("======== 工人会话 %d 个（%s）========" % (len(files), "、".join(w.rstrip("/\\")[-28:] for w in worker_dirs)))
tot = collections.Counter()
scanned = [(f, scan(f, start_s, until_s)) for f in files]  # 工人记录与调度记录同口径：按 start 与 until 逐条截（与 cost-tally 对齐；2027-01-01 前不按 start 截）
scanned.sort(key=lambda x: (x[1]["stamps"][0] if x[1]["stamps"] else "", os.path.basename(x[0])))  # 块序跟窗内首条记录的时刻走、再按文件名——不按修改时间（续派会让它变新，同窗重算的块序就变）
for f, r in scanned:
    lead = next((t for _, t in r["humans"] if not t.startswith("You are working inside Orca")), "") or r["hint"]  # 窗内没有开工交代时用全文件第一条用户文字
    role = re.search(r"角色[:：]\s*([^\n，,。；;（(]{1,16})", lead)
    perm = collections.Counter()
    tools = collections.Counter()
    wt = collections.Counter()
    shell_flag = []
    denied = []
    for tid in r["order"]:
        u = r["uses"][tid]
        name = u["name"]
        inp = u["input"]
        tools[name] += 1
        res = r["results"].get(tid)
        perm[perm_key(res)] += 1
        if res and res["decision"][0] == "reject":
            denied.append("%s %s %s" % (local(res["ts"]), name, "/".join(x for x in res["decision"] if x)))
        if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            wt[area(inp.get("file_path"))] += 1
        if name == "Bash":
            fc = flat(inp.get("command") or "")
            if re.search(r"\bpush\b|\buv add\b|\buv remove\b|\buv pip\b|pip install|\bnpm\b|\bpnpm\b|\.env\b|secrets|\breset\b|\brebase\b|\bmerge\b|\bcheckout\b|\bswitch\b|\bicacls\b", fc, re.I) or touches(MAIN_NAKED, npath(fc)) or touches(WT_NAKED, npath(fc)):
                shell_flag.append("    %s｜%s" % (local(u["ts"]), fc[:220]))
    say("-- %s｜承担派活：%s｜角色线索「%s」｜%s" % (os.path.basename(f)[:8], "、".join(task_no.get(t, t) for t in r["task_ids"]) or "?", (role.group(1).strip() if role else "?")[:16], token_summary(r)))
    say("   工具：%s" % "、".join("%s×%d" % kv for kv in tools.most_common(8)))
    say("   权限判定：%s%s" % ("、".join("%s×%d" % kv for kv in perm.most_common()), ("；被拒：" + "；".join(denied)) if denied else "；被拒 0"))
    say("   编辑写入位置：%s" % "、".join("%s×%d" % kv for kv in wt.most_common()))
    if shell_flag:
        say("   值得过目的 shell %d 条：" % len(shell_flag))
        L.extend(shell_flag[:10])
    tot["responses"] += r["responses"]
    tot["sum"] += r["sum"]
    for k in USAGE_KEYS:
        tot[k] += r["tokens"][k]
say("工人合计：响应 %d 次；token %d（缓存读取 %d，输入 %d，输出 %d）" % (tot["responses"], tot["sum"], tot["cache_read_input_tokens"], tot["input_tokens"], tot["output_tokens"]))
say("全场合计（调度＋工人）：响应 %d 次；token %d（调度占 %.0f%%）" % (tot["responses"] + d["responses"], tot["sum"] + d["sum"], 100.0 * d["sum"] / (tot["sum"] + d["sum"]) if (tot["sum"] + d["sum"]) else 0))

with io.open(out_path, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(L) + "\n")
print("\n".join(L))
