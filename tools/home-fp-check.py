# 入库件（tools/，2026-12-27 起）：只读核对调度 bot 家目录受管件与上次装机后的清单是否逐件相同（未装机则应全同）。
# 用法：python -X utf8 -I home-fp-check.py <清单文件> <家目录>
import hashlib
import io
import os
import re
import sys

lst, home = sys.argv[1], sys.argv[2]
rows = []
for line in io.open(lst, encoding="utf-8"):
    # 清单格式：<sha256 前 16 位>  <字节数>  <相对路径>
    m = re.match(r"^([0-9a-f]{16})\s+(\d+)\s+(.+?)\s*$", line)
    if m:
        rows.append((m.group(1), int(m.group(2)), m.group(3)))
assert 1 <= len(rows) <= 40, len(rows)
same = diff = missing = 0
for h, size, name in rows:
    p = os.path.join(home, name)
    if not os.path.isfile(p):
        missing += 1
        print("MISSING", name)
        continue
    data = open(p, "rb").read()
    if hashlib.sha256(data).hexdigest()[:16] == h and len(data) == size:
        same += 1
    else:
        diff += 1
        print("DIFF", name)
print("SUMMARY listed=%d same=%d diff=%d missing=%d" % (len(rows), same, diff, missing))
