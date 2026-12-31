# 冒烟取证用：按 Claude Code 会话记录（.jsonl）汇总模型请求与 token（入库件，2026-12-27 起在 tools/；只读）
# 口径：同一 message.id 的多行只算一次模型响应（取该 id 最后一行的 usage）；usage 里所有数值键分别求和
# 输出首行「# window start=<值或none> until=<值>」——不带 --start 时 start=none；--until 不传＝脚本启动时的 UTC 时刻。
# 用法：python -X utf8 -I cost-tally.py [--start <起始UTC（ISO）；不传＝不限起始>] [--until <结束UTC（ISO）>] <会话记录.jsonl | 项目目录> [...]
#   传目录时汇总目录下全部 .jsonl，并逐份列一行；给了时间窗就只计窗内记录（窗界含两端）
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
        "model": model,
        "responses": len(order),
        **tot,
        "sum": sum(tot.values()),
        "first": (first_ts or "")[11:19],
        "last": (last_ts or "")[11:19],
    }


_ap = argparse.ArgumentParser(allow_abbrev=False)
_ap.add_argument("--start", default="", help="起始时间UTC（ISO）；不传＝不限起始")
_ap.add_argument("--until", default="", help="结束时间UTC（ISO）；不传＝脚本启动时的 UTC 时刻")
_ap.add_argument("targets", nargs="+", help="会话记录 .jsonl 或项目目录")
args = _ap.parse_args()
start_s = (args.start + ":00:00")[:19] if args.start else ""
until_s = (args.until + ":00:00")[:19] if args.until else datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
targets = []
for a in args.targets:
    if os.path.isdir(a):
        targets += sorted(glob.glob(os.path.join(a, "*.jsonl")), key=os.path.getmtime)
    else:
        targets.append(a)
grand = {"responses": 0, "sum": 0}
for k in usage_keys:
    grand[k] = 0
print("# window start=%s until=%s" % (start_s or "none", until_s))
print("%-9s %-16s %5s %11s %11s %11s %11s %12s  %s" % ("file", "model", "resp", "input", "output", "cache_w", "cache_r", "sum", "UTC span"))
for t in targets:
    r = tally(t, start_s, until_s)
    print("%-9s %-16s %5d %11d %11d %11d %11d %12d  %s→%s" % (r["file"], r["model"], r["responses"], r["input_tokens"], r["output_tokens"], r["cache_creation_input_tokens"], r["cache_read_input_tokens"], r["sum"], r["first"], r["last"]))
    grand["responses"] += r["responses"]
    grand["sum"] += r["sum"]
    for k in usage_keys:
        grand[k] += r[k]
print("TOTAL files=%d responses=%d input=%d output=%d cache_w=%d cache_r=%d sum=%d" % (len(targets), grand["responses"], grand["input_tokens"], grand["output_tokens"], grand["cache_creation_input_tokens"], grand["cache_read_input_tokens"], grand["sum"]))
