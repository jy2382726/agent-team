#!/usr/bin/env bash
# 团队/ 装法与文档钉（入库件，2026-12-27 起在 tools/）。文件名沿用 sp-flowcut-verify.sh（原名出自 2026-12-24 流程减法三处批）。
# 2026-12-26 条文分层：钉 调度约定 的 30 条内容钉与结构钉退役（设计稿 附六；约定只核「装进去的与源头一致」与字数预算，
#   铁律逐字钉与条目、骨架的结构钉见 sp-layering-verify.sh）。
# 现覆盖：角色任务书/计划.md 第 4 步、角色任务书/审查.md 计划审查清单、README 装法表、接入步骤第 5 步、打包脚本认得两份参考件。
# 用法：bash sp-flowcut-verify.sh <仓库根> <基点提交（留着不用，运行器统一传参）> <verify 目录（绝对路径——本脚本会切到仓库根）>
set -u
ROOT="${1:?usage: sp-flowcut-verify.sh <repo-root> <base-commit> <verify-dir>}"
BASE="${2:?base commit}"
VD="${3:?verify dir}"
cd "$ROOT" || exit 2
fail=0; pass=0
ok() { echo "PASS  $1"; pass=$((pass+1)); }
bad() { echo "FAIL  $1"; fail=$((fail+1)); }
has() { grep -qF -- "$2" "$1" && ok "$3" || bad "$3"; }
F="团队/调度约定.md"
P="团队/角色任务书/计划.md"
R="团队/角色任务书/审查.md"
M="团队/README.md"
J="团队/接入步骤.md"

# ---- ② 计划阶段只核事实 ----
has "$P" "4. 起草核对只核事实" "② 计划任务书 第 4 步 只核事实"
has "$P" "不写参考实现、不做变异测试——测试的判别力归计划审查管" "② 计划任务书 第 4 步 不写参考实现、不做变异测试"
has "$P" "不写代码、不写测试" "② 计划任务书 禁区句仍在"
n=$(grep -cE "参考实现|变异测试" "$P"); [ "$n" -eq 1 ] && ok "② 计划任务书里这两个词只在第 4 步那一句出现" || bad "② 计划任务书里参考实现／变异测试出现在 $n 行"
has "$R" "测试的判别力也归这一关核（计划工人只核事实，不写参考实现、不做变异测试）" "② 审查任务书 计划审查清单第④项认领测试判别力"

# ---- ③ 范式增补两节的装法（README、接入步骤、打包脚本）----
has "$M" 'references/范式增补-BMAD.md`、`范式增补-SP.md' "③ README 装法表 两节增补的装法"
has "$M" "核心约定、自检、家目录里谁放什么三节" "③ README 运行规则行写明三节"
has "$J" '「BMAD 项目增补」「SP 项目增补」两节 → `skills/agent-team-dispatch/references/范式增补-BMAD.md`、`范式增补-SP.md`' "③ 接入步骤 第 5 步 两节增补的去向"
has "$VD/sp-bot-pack.py" '范式增补-BMAD.md' "打包脚本 认得 BMAD 参考件"
has "$VD/sp-bot-pack.py" '范式增补-SP.md' "打包脚本 认得 SP 参考件"
echo "SUMMARY pass=$pass fail=$fail"
[ "$fail" -eq 0 ]
