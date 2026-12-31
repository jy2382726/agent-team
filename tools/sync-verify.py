# 入库件（tools/）：v1.39.0 同步的核对脚本——改后的文件与库逐字节／逐行比对，项目侧内容与改前逐字节比对
# 用法：python -X utf8 -I sync-verify.py <仓库根> <库根> <基点提交>；全过退出 0，否则 1
import io
import os
import subprocess
import sys

root, lib, base = sys.argv[1], sys.argv[2], sys.argv[3]
# 第 4 个可选参数＝预期相对基点改动的文件清单（逗号分隔）；不给＝v1.39.0 那次的五个
EXPECT = sys.argv[4].split(",") if len(sys.argv) > 4 else ["AGENTS.md", "00-项目入口.md", "流程契约.md", "templates/计划模板.md", "docs/40-变更与恢复/交接卡说明.md"]
NL = chr(10)
ok, bad = 0, []


def yes(cond, label):
    global ok
    if cond:
        ok += 1
        print("PASS  " + label)
    else:
        bad.append(label)
        print("FAIL  " + label)


def rb(p):
    return io.open(p, "rb").read() if os.path.isfile(p) else None


def lines(b):
    return b.decode("utf-8").replace(chr(13), "").split(NL) if b is not None else []


def git_blob(rel):
    r = subprocess.run(["git", "-C", root, "show", base + ":" + rel], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def cut(ls, a, b):
    ia = [k for k, l in enumerate(ls) if l.startswith(a)]
    if not ia:
        return None
    ib = [k for k, l in enumerate(ls) if l.startswith(b)] if b else []
    return ls[ia[0]:(ib[0] if ib else len(ls))]


TOUCH = ["AGENTS.md", "00-项目入口.md", "流程契约.md", "templates/计划模板.md", "docs/40-变更与恢复/交接卡说明.md"]

# 第 1 步：整件
for rel in ["流程契约.md", "兼容性契约.md", os.path.join("templates", "计划模板.md"), os.path.join("templates", "设计稿检查单.md")]:
    a, b = rb(os.path.join(root, rel)), rb(os.path.join(lib, "scaffold-sp", rel))
    yes(a is not None and a == b, "第 1 步 %s 与库 scaffold-sp 同名件逐字节相同" % rel.replace(os.sep, "/"))
# docs 全树
def tree(d):
    out = {}
    for dp, _dn, fn in os.walk(d):
        for f in fn:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, d).replace(os.sep, "/")] = rb(p)
    return out


td, tl = tree(os.path.join(root, "docs")), tree(os.path.join(lib, "docs"))
diffs = sorted(k for k in set(td) | set(tl) if td.get(k) != tl.get(k))
yes(not diffs, "docs/ 全树与库逐字节相同（文件数 %d／%d）" % (len(td), len(tl)) if not diffs else "docs/ 全树与库相同（不同：%s）" % diffs[:5])

# 第 2 步：AGENTS.md 三块对库、参数卡对改前
A = lines(rb(os.path.join(root, "AGENTS.md")))
B = lines(rb(os.path.join(lib, "scaffold-sp", "AGENTS.md")))
A0 = lines(git_blob("AGENTS.md"))
YAML = chr(96) * 3 + "yaml"
for name, a, b in [("宪法块", "# 项目宪法", "## 人读输出规则"), ("人读输出规则", "## 人读输出规则", YAML), ("流程偏好声明（块 3）", "## 流程偏好声明", None)]:
    x, y = cut(A, a, b), cut(B, a, b)
    yes(x is not None and x == y, "第 2 步 AGENTS.md %s 与库 scaffold-sp 同段逐行相同（%d 行）" % (name, len(x or [])))
yes(cut(A, YAML, "## 流程偏好声明") == cut(A0, YAML, "## 流程偏好声明"), "参数卡与改前逐行相同（项目自填字段保留）")
yes(any("团队编排下（调度不写仓库），控制者／主会话的落座与入口落盘由当次工人承担、调度定稿内容。" == l.strip() for l in A), "块 3 含 v1.39.0 团队编排句")

# 第 6 步：入口
MF = "> 更新本文件前必须重读全文"
X = lines(rb(os.path.join(root, "00-项目入口.md")))
Y = lines(rb(os.path.join(lib, "scaffold-sp", "00-项目入口.md")))
X0 = lines(git_blob("00-项目入口.md"))
fx, fy = cut(X, MF, None), cut(Y, MF, None)
yes(fx is not None and fx == fy, "第 6 步 入口页脚规则句与库 scaffold-sp 同段逐行相同（%d 行）" % len(fx or []))
px = X[:len(X) - len(fx)] if fx is not None else None
p0 = X0[:len(X0) - len(cut(X0, MF, None))] if cut(X0, MF, None) is not None else None
yes(px is not None and px == p0, "入口页脚之前的各行与改前逐行相同（项目侧内容不动，%d 行）" % len(px or []))
yes(any(l.startswith("最后写入时间") and "superpowers 版本：7.0.2" in l for l in X), "入口「superpowers 版本」行＝7.0.2（与基线行同）")

# 其他
for rel in TOUCH:
    body = rb(os.path.join(root, rel))
    yes(body is not None and b"\r" not in body, "零回车符：%s" % rel)
r = subprocess.run(["git", "-C", root, "-c", "core.quotepath=false", "diff", "--name-only", base], capture_output=True)
changed = sorted(x for x in r.stdout.decode("utf-8").splitlines() if x.strip())
yes(changed == sorted(EXPECT), "相对基点改动的文件恰为预期清单（%d 个；实得 %d 个：%s）" % (len(EXPECT), len(changed), changed[:6]))
# v1.40.0（悬空指针与页脚库字两件批，2026-12-23）
yes(any("计划审核门（宪法总纲取舍二「底线不裁」所列审核门之一" in l for l in A), "块 3「计划审核门」括注＝v1.40.0 新写法（不再指向计划模板里已删的词）")
yes(fx is not None and not any("见库 docs" in l for l in fx), "入口页脚不含「见库 docs」（v1.40.0 删「库」字）")
fc = lines(rb(os.path.join(root, "流程契约.md")))
yes(any(l.strip() == "版本：v1.43.0" for l in fc), "流程契约版本行＝v1.43.0")
jd = lines(rb(os.path.join(root, "docs", "40-变更与恢复", "交接卡说明.md")))
yes(any("卡其余字段过期时" in l and "仍须读" in l for l in jd), "交接卡说明使用规则第二条含「过期时仍须读」句")
# v1.41.0（起草核对射程收口批，2026-12-25）
pt = lines(rb(os.path.join(root, "templates", "计划模板.md")))
yes(any("新测试、新代码的期望值属起草预期（按设计稿与用例数推算），不为取值先写参照实现或预跑新测试" in l for l in pt), "计划模板含 v1.41.0 起草核对射程句")
# v1.42.0（终审时点补句批，2026-12-27）
yes(sum("时点＝最后一个实施任务之后、收尾固定步骤之前" in l for l in fc) == 2, "流程契约终审时点括注恰两处（座位表审查行＋两模式段）")
yes(any("全分支终审时点＝最后一个实施任务之后、本收尾任务之前" in l for l in pt), "计划模板收尾任务节含 v1.42.0 终审时点说明行")
# v1.43.0（团队并发批，2026-12-30 落库；agent-team 2026-12-31 同步）
yes(sum(l.startswith("| 团队并发 |") for l in fc) == 1, "流程契约座位表「团队并发」行恰一处")
yes(any(l.startswith("团队并发注记（v1.43.0）") for l in fc), "流程契约含「团队并发注记（v1.43.0）」段")
for key, name in [("- 拆分：并行的最小单位是计划里的一个实施任务", "拆分"), ("- 并入与合并门：任务分支只并入集成分支，不直接进基分支", "并入与合并门"), ("- 审查：每任务审查在各任务分支上做", "审查"), ("- 座位：每任务四元组仍只有一个座位＝计划任务槽", "座位"), ("- 共享文件：00-项目入口.md、决策卡、交接卡在并行期间仍只有一个写入座位", "共享文件")]:
    yes(sum(l.startswith(key) for l in fc) == 1, "团队并发注记「%s」条恰一处" % name)
yes(any(l.startswith("| 00-项目入口.md 写入权 |") and "计划内并行期间任务分支上的工人不写入口" in l for l in fc), "座位表入口写入权行含并行期指针（任务分支上的工人不写入口）")
yes(any("计划内并行时，本任务只在本计划工作分支（集成分支）上、全部任务分支并入之后执行一次，任务分支上不做。" in l for l in pt), "计划模板收尾任务节含 v1.43.0 计划内并行说明句")

print("SUMMARY pass=%d fail=%d" % (ok, len(bad)))
sys.exit(1 if bad else 0)
