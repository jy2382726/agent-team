#!/usr/bin/env bash
# 条文分层后的瘦身验证（入库件，2026-12-27 起在 tools/；2026-12-26 条文分层批，设计稿 附六）。四条：
#   ① 铁律五条逐字钉：「身份与铁律」节正文（装进 SOUL.md 的那一段）的 sha256 前 16 位＝钉值，并与基点相同。改铁律须库主点头后重钉。
#      钉值史：df33ef8299c431f3（2026-12-26 分层批所据的原文）→ 49e10925c332448b（2026-12-29 场一回看批：铁律 3 加一句、按独立审查取短写法，决策卡.md 已决事项 53；基点随批改）。
#   ② 第 1–33 条编号在位且各在其节（保外部引用不断）。
#   ③ SP 流程骨架十一条目、④ BMAD 流程骨架六条目——只数条目与首词，不钉整行（骨架行在约定层、走字数预算）。
# 约定句与手册不再逐字钉：装进去的与源头一致由 sp-bot-pack.py 核，改没改对看下一场调度的行为读数。
# 用法：bash sp-layering-verify.sh <仓库根> <基点提交（铁律钉值所据的提交）>
set -u
ROOT="${1:?usage: sp-layering-verify.sh <repo-root> <base-commit>}"
BASE="${2:?base commit}"
cd "$ROOT" || exit 2
fail=0; pass=0
ok() { echo "PASS  $1"; pass=$((pass+1)); }
bad() { echo "FAIL  $1"; fail=$((fail+1)); }
F="团队/调度约定.md"
PIN="49e10925c332448b"

# ①② 在一段 Python 里算（切法与装机脚本 parts() 相同），只输出两行结果
RES=$(python -X utf8 -I - "$F" "$BASE" <<'PY'
import hashlib, io, re, subprocess, sys
F, BASE = sys.argv[1], sys.argv[2]
IDENT = "## 身份与铁律（装进 SOUL.md）"
RULES = "## 运行规则（装进 skills/agent-team-dispatch/SKILL.md）"


def soul_hash(text):
    ls = text.split("\n")
    a, b = ls.index(IDENT), ls.index(RULES)
    body = "\n".join(ls[a + 1:b]).strip("\n") + "\n"
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16], len(body)


cur = io.open(F, encoding="utf-8", newline="").read()
base = subprocess.run(["git", "show", "%s:%s" % (BASE, F)], capture_output=True).stdout.decode("utf-8")
h_cur, n = soul_hash(cur)
h_base, _ = soul_hash(base)
print("SOUL %s %s %s" % (h_cur, h_base, "same" if h_cur == h_base else "diff"))
nums, where, sec = [], [], None
for l in cur.split("\n"):
    if l.startswith("### 核心约定"):
        sec = "core"
    elif l.startswith("## BMAD 项目增补"):
        sec = "bmad"
    elif l.startswith("## SP 项目增补"):
        sec = "sp"
    m = re.match(r"^(\d+)\. \*\*", l)
    if m:
        nums.append(int(m.group(1)))
        where.append(sec)
right = [n for n, s in zip(nums, where) if not (1 <= n <= 14 and s == "core" or 15 <= n <= 24 and s == "bmad" or 25 <= n <= 33 and s == "sp")]
print("CLAUSES %s %d %s" % ("ok" if nums == list(range(1, 34)) and not right else "bad", len(nums), ",".join(str(x) for x in right)))
PY
)
h_cur=$(printf '%s\n' "$RES" | awk '$1 == "SOUL" {print $2}')
h_base=$(printf '%s\n' "$RES" | awk '$1 == "SOUL" {print $3}')
same=$(printf '%s\n' "$RES" | awk '$1 == "SOUL" {print $4}')
[ -n "$h_cur" ] && [ "$h_cur" = "$PIN" ] && [ "$same" = "same" ] && ok "铁律五条逐字钉住（SOUL.md 正文 sha256 前 16 位＝$h_cur，与基点 $BASE 相同）" \
  || bad "铁律层被改动或读不到：现为 ${h_cur:-取不到}（对基点 ${h_base:-取不到}：${same:-?}），钉值 $PIN——改铁律须库主点头后重钉"
c_state=$(printf '%s\n' "$RES" | awk '$1 == "CLAUSES" {print $2}')
c_n=$(printf '%s\n' "$RES" | awk '$1 == "CLAUSES" {print $3}')
c_bad=$(printf '%s\n' "$RES" | awk '$1 == "CLAUSES" {print $4}')
[ "$c_state" = "ok" ] && ok "第 1–33 条编号在位且各在其节（读到 $c_n 条）" || bad "条目编号或位置不对：读到 ${c_n:-?} 条，不在自己节里的：${c_bad:-无}"

# ③④ 骨架条目：取骨架标题之后、本范式第一条之前的「- **」行，抽出首词
skel() {  # $1＝骨架标题（字面）  $2＝停止行的正则  → 打印条目首词，空格分隔
  local a b
  a=$(grep -nF -- "$1" "$F" | head -1 | cut -d: -f1)
  b=$(grep -nE -- "$2" "$F" | head -1 | cut -d: -f1)
  { [ -n "$a" ] && [ -n "$b" ] && [ "$b" -gt "$a" ]; } || { echo ""; return; }
  sed -n "$((a + 1)),$((b - 1))p" "$F" | grep -E '^- \*\*' | sed -e 's/^- \*\*//' -e 's/\*\*.*//' | tr '\n' ' '
}
SP_WANT="澄清 设计核对 落设计稿 写计划 计划审查 预检计划 逐任务 终审 验收 收尾 释放 "
BM_WANT="澄清与规划 切片 落标记 逐票建造 验收 点票收尾 "
sp_got=$(skel "### SP 流程骨架" '^25\. ')
bm_got=$(skel "### BMAD 流程骨架" '^15\. ')
[ "$sp_got" = "$SP_WANT" ] && ok "SP 流程骨架十一条目" || bad "SP 流程骨架十一条目（实得：${sp_got:-无}）"
[ "$bm_got" = "$BM_WANT" ] && ok "BMAD 流程骨架六条目" || bad "BMAD 流程骨架六条目（实得：${bm_got:-无}）"

echo "SUMMARY pass=$pass fail=$fail"
[ "$fail" -eq 0 ]
