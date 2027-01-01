# 冒烟取证用：按 Claude Code 会话记录（.jsonl）汇总模型请求与 token（入库件，2026-12-27 起在 tools/；只读）
# 口径：同一 message.id 的多行只算一次模型响应（取该 id 最后一行的 usage）；usage 里所有数值键分别求和
# 输出首行「# window start=<值或none> until=<值>」——不带 --start 时 start=none；--until 不传＝脚本启动时的 UTC 时刻。
# 用法：python -X utf8 -I cost-tally.py [--start <起始UTC（ISO）；不传＝不限起始>] [--until <结束UTC（ISO）>] <会话记录.jsonl | 项目目录> [...]
#   传目录时汇总目录下全部 .jsonl，并逐份列一行；给了时间窗就只计窗内记录（窗界含两端）；同一份文件给两遍只算一份
#   行序（2027-01-01 起）＝窗内首条记录的时刻、再按完整文件名——不按文件修改时间（续派会让它变新，同窗重算的行序会跟着变）
import argparse
import glob
import io
import json
import os
from datetime import datetime, timezone

usage_keys = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


def tally(path, start_s="", until_s=""):
    seen = {}
    order = []
    first_ts = last_ts = None
    model = None
    for ln in io.open(path, encoding="utf-8", errors="replace").read().splitlines():
        try:
            j = json.loads(ln)
        except ValueError:
            continue
        if j.get("type") != "assistant":
            continue
        m = j.get("message") or {}
        mid = m.get("id") or j.get("uuid")
        u = m.get("usage") or {}
        ts = j.get("timestamp") or ""
        if start_s and ts and ts < start_s:
            continue
        if until_s and ts and ts[:19] > until_s:  # 记录时间戳带 Z 后缀，比到秒位才不误伤恰在窗界的记录
            continue
        if ts:
            first_ts = first_ts or ts
            last_ts = ts
        if model is None and m.get("model"):
            model = m.get("model")
        if mid not in seen:
            order.append(mid)
        seen[mid] = {k: (u.get(k) or 0) for k in usage_keys}
    tot = {k: 0 for k in usage_keys}
    for mid in order:
        for k in usage_keys:
            tot[k] += seen[mid][k]
    return {
        "file": os.path.basename(path)[:8],
        "name": os.path.basename(path),
        "model": model,
        "responses": len(order),
        **tot,
        "sum": sum(tot.values()),
        "first": (first_ts or "")[11:19],
        "first_full": first_ts or "",
        "last": (last_ts or "")[11:19],
    }


def _moment(s):
    s = (s + ":00:00")[:19]  # 不足秒的给法补足到秒（如 2026-12-25T14:44）
    try:
        datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        raise argparse.ArgumentTypeError("不是 UTC ISO 时刻（形如 2026-12-25T14:44 或 2026-12-25T14:44:30）：%s" % s)
    return s


def window_state(path, start_s="", until_s=""):
    """只扫时间戳：有没有落窗内的记录、有没有晚于 until 的记录——窗内零命中且含窗后记录的会话文件不列、不计入 files
    （同窗重算时目录里多出的窗后新会话不并进快照对账；全是窗前记录的文件不在此列、照旧列出）。"""
    after = False
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        try:
            ts = json.loads(ln).get("timestamp") or ""
        except ValueError:
            continue
        if start_s and ts and ts < start_s:
            continue
        if until_s and ts and ts[:19] > until_s:
            after = True
            continue
        if ts:
            return True, True
    return False, after


_ap = argparse.ArgumentParser(allow_abbrev=False)
_ap.add_argument("--start", default=None, type=_moment, help="起始时间UTC（ISO）；不传＝不限起始")
_ap.add_argument("--until", default=None, type=_moment, help="结束时间UTC（ISO）；不传＝脚本启动时的 UTC 时刻")
_ap.add_argument("targets", nargs="+", help="会话记录 .jsonl 或项目目录")
args = _ap.parse_args()
start_s = args.start or ""  # _moment 已补足到秒并校验过（不传＝空＝不限起始）
until_s = args.until or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
targets = []
for a in args.targets:
    if os.path.isdir(a):
        targets += sorted(glob.glob(os.path.join(a, "*.jsonl")))
    else:
        targets.append(a)
uniq, seen = [], set()
for t in targets:  # 目录与它里面的单个文件同时给时只算一份
    key = os.path.normcase(os.path.abspath(t))
    if key not in seen:
        seen.add(key)
        uniq.append(t)
targets = uniq
targets = [t for t in targets if window_state(t, start_s, until_s) != (False, True)]  # 窗内零命中且有窗后记录的剔除；全窗前记录的照旧列出
grand = {"responses": 0, "sum": 0}
for k in usage_keys:
    grand[k] = 0
print("# window start=%s until=%s" % (start_s or "none", until_s))
print("%-9s %-16s %5s %11s %11s %11s %11s %12s  %s" % ("file", "model", "resp", "input", "output", "cache_w", "cache_r", "sum", "UTC span"))
rows = [tally(t, start_s, until_s) for t in targets]
rows.sort(key=lambda r: (r["first_full"], r["name"]))  # 行序跟窗内首条记录的时刻走、再按完整文件名——不按修改时间
for r in rows:
    print("%-9s %-16s %5d %11d %11d %11d %11d %12d  %s→%s" % (r["file"], r["model"], r["responses"], r["input_tokens"], r["output_tokens"], r["cache_creation_input_tokens"], r["cache_read_input_tokens"], r["sum"], r["first"], r["last"]))
    grand["responses"] += r["responses"]
    grand["sum"] += r["sum"]
    for k in usage_keys:
        grand[k] += r[k]
print("TOTAL files=%d responses=%d input=%d output=%d cache_w=%d cache_r=%d sum=%d" % (len(targets), grand["responses"], grand["input_tokens"], grand["output_tokens"], grand["cache_creation_input_tokens"], grand["cache_read_input_tokens"], grand["sum"]))
