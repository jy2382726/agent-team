# 入库件（tools/）：agent-team 同步方法库 v1.39.0（库 README「SP 流程模式升级」第 1、2、6 步＋docs 交接卡说明）——在隔离工作树里落盘
# 用法：python -X utf8 -I sync-apply.py <工作树根> <库根>；只写工作树里的五个文件。这是 v1.39.0 那一次的套用脚本，下次同步照它的做法另写、不直接重跑。
import io
import os
import shutil
import sys

wt, lib = sys.argv[1], sys.argv[2]
NL = chr(10)


def rd(p):
    return io.open(p, encoding="utf-8", newline="").read()


def wr(p, s):
    assert chr(13) not in s, p
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def tail_from(lines, marker):
    idx = [k for k, l in enumerate(lines) if l.startswith(marker)]
    assert len(idx) == 1, (marker, len(idx))
    return idx[0]


# 第 1 步：整件覆盖（库根与 scaffold-sp 两份同文，事先核过）
for rel in ["流程契约.md", os.path.join("templates", "计划模板.md"), os.path.join("docs", "40-变更与恢复", "交接卡说明.md")]:
    src_root, src_sp = os.path.join(lib, rel), os.path.join(lib, "scaffold-sp", rel)
    if os.path.isfile(src_sp):
        assert io.open(src_root, "rb").read() == io.open(src_sp, "rb").read(), rel
    body = io.open(src_root, "rb").read()
    assert b"\r" not in body, rel
    shutil.copyfile(src_root, os.path.join(wt, rel))
    print("copied %s (%d bytes)" % (rel, len(body)))

# 第 2 步：AGENTS.md 块 3（流程偏好声明，至文末）整块替换为库 scaffold-sp/AGENTS.md 当前版
M3 = "## 流程偏好声明"
a = rd(os.path.join(wt, "AGENTS.md")).split(NL)
b = rd(os.path.join(lib, "scaffold-sp", "AGENTS.md")).split(NL)
ia, ib = tail_from(a, M3), tail_from(b, M3)
new_a = a[:ia] + b[ib:]
wr(os.path.join(wt, "AGENTS.md"), NL.join(new_a))
print("AGENTS.md block3 replaced: %d -> %d lines" % (len(a), len(new_a)))

# 第 6 步：入口页脚规则句（自「> 更新本文件前必须重读全文」起至文末）替换为库 scaffold-sp 同段当前版；项目侧内容不动
MF = "> 更新本文件前必须重读全文"
x = rd(os.path.join(wt, "00-项目入口.md")).split(NL)
y = rd(os.path.join(lib, "scaffold-sp", "00-项目入口.md")).split(NL)
ix, iy = tail_from(x, MF), tail_from(y, MF)
new_x = x[:ix] + y[iy:]
wr(os.path.join(wt, "00-项目入口.md"), NL.join(new_x))
print("entry footer replaced: %d -> %d lines" % (len(x), len(new_x)))
