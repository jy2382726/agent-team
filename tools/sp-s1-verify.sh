#!/usr/bin/env bash
# SP S1 任务书验证脚本（入库件，2026-12-27 起在 tools/；计划 Task 1 验证计划其二、其三、其四）
# 用法：bash sp-s1-verify.sh <仓库根> <基点提交>
set -u
ROOT="${1:?usage: sp-s1-verify.sh <repo-root> <base-sha>}"
BASE="${2:?base sha}"
cd "$ROOT" || exit 2
D="团队/角色任务书"
fail=0
pass=0
ok() { echo "PASS  $1"; pass=$((pass+1)); }
bad() { echo "FAIL  $1"; fail=$((fail+1)); }
has() { grep -qF -- "$2" "$1" && ok "$3" || bad "$3"; }

titles=(文书 计划 实施 审查 收尾)
secs=(身份与职责 调用的技能 输入 步骤 输出 完成判据 写入范围 禁区)
exp=$(printf '## %s\n' "${secs[@]}")

for t in "${titles[@]}"; do
  f="$D/$t.md"
  [ -f "$f" ] || { bad "$t 缺文件 $f"; continue; }
  [ "$(head -1 "$f" | tr -d '\r')" = "# 角色任务书：SP-$t（工人）" ] && ok "$t 首行逐字" || bad "$t 首行逐字"
  has "$f" "> 本任务书随派活说明第三段全文附上；工人开工先读派活说明、本任务书与项目 AGENTS.md。" "$t 引用行逐字"
  got=$(grep "^## " "$f" | tr -d '\r')
  [ "$got" = "$exp" ] && ok "$t 八节标题 8/8 按序且无多余二级节" || bad "$t 八节标题"
  first=$(grep -A1 "^## 写入范围" "$f" | sed -n '2p' | tr -d '\r')
  # 2026-12-22 回看批（回看卡二.6，库主批）：收尾工人改起在主检出，首行口径与另四份不同；另四份仍逐字
  if [ "$t" = "收尾" ]; then
    exp_first="项目根：<项目根>（由调度在派活说明里填绝对路径，正斜杠；工作区＝主检出——基分支所在的目录，路径见派活说明「二、项目与边界」）"
  else
    exp_first="项目根：<项目根>（由调度在派活说明里填绝对路径，正斜杠；工作区是它的 Orca 工作树，路径与分支见派活说明「二、项目与边界」）"
  fi
  [ "$first" = "$exp_first" ] && ok "$t 写入范围首行逐字" || bad "$t 写入范围首行逐字"
  lines=$(wc -l < "$f")
  [ "$lines" -le 80 ] && ok "$t 体量 $lines 行 ≤80" || bad "$t 体量 $lines 行"
  # 回车符数法用 tr（本机 Git Bash 下 grep -c $'\r' 会把每行都算命中，2026-12-20 实测，不可用）
  [ "$(tr -cd '\r' < "$f" | wc -c)" -eq 0 ] && ok "$t 零回车符" || bad "$t 含回车符"
done

# 关键句（计划 Task 1 Interfaces「必在的关键句」）
has "$D/文书.md" "逐字节" "文书 含「逐字节」"
has "$D/文书.md" "不改写" "文书 含「不改写」"
for p in "计划审核门" "收尾固定步骤" "using-git-worktrees" "writing-plans" "templates/计划模板.md"; do has "$D/计划.md" "$p" "计划 含「$p」"; done
for p in "你不是控制者" "不建工作区、不切分支" "完成声明"; do has "$D/实施.md" "$p" "实施 含「$p」"; done
for p in "设计核对" "计划审查" "任务审查" "终审" "零发现" "逐条待索" "零写入" "计划（或需求要点）"; do has "$D/审查.md" "$p" "审查 含「$p」"; done
grep -qF "分段交回" "$D/审查.md" && bad "审查 残留旧口径「分段交回」（依赖未证通道）" || ok "审查 无「分段交回」"
for p in "finishing-a-development-branch" "写前重读" "清单之外" "其余留置"; do has "$D/收尾.md" "$p" "收尾 含「$p」"; done
has "$D/实施.md" "完整报告写进" "实施 含「完整报告写进」（先写报告文件）"
has "$D/实施.md" "以本任务书为准" "实施 含报告格式优先级句"
has "$D/文书.md" "设计稿完成／交接边界" "文书 含入口指针行落盘（设计稿完成／交接边界）"
has "$D/文书.md" "系统临时目录" "文书 正文走系统临时目录的文件"
has "$D/计划.md" "计划生成边界" "计划 含入口指针行落盘（计划生成边界）"
has "$D/计划.md" "入口计划指针行" "计划 写入范围含入口指针行"
has "$D/审查.md" "git rev-parse HEAD" "审查 报 HEAD 读数"
has "$D/收尾.md" '`worktrees/`' "收尾 清理例外引文含两个前缀"
has "团队/派活说明格式.md" "当前分支" "派活说明格式 二段字段含当前分支"
has "团队/接入步骤.md" "嵌套层数上限" "接入步骤 含工作者嵌套层数上限设 1"
for t in 文书 计划 实施 收尾; do has "$D/$t.md" "主检出里库主的未提交改动一律保留" "$t 禁区句用通用条款第 4 条措辞"; done

# 旧口径排查：五份里不得把工作区说成主检出。按句切分再匹配——必须用 awk 按多字节标点切（tr 是按字节替换，会把汉字切碎，2026-12-20 实测失效）
# 2026-12-22 回看批（回看卡二.6）：收尾工人改起在主检出，收尾任务书不在排查之列——另四份仍不得把工作区说成主检出
old=0
for t in 文书 计划 实施 审查; do
  c=$(awk '{gsub(/[；。]/,"\n"); print}' "$D/$t.md" | grep -c "工作区.*主检出\|在主检出")
  old=$((old+c))
done
[ "$old" -eq 0 ] && ok "旧口径排查：文书／计划／实施／审查把工作区说成主检出的句子 0 处（按句匹配）" || bad "旧口径排查命中 $old 句"
has "$D/收尾.md" "工作区＝主检出" "收尾 写入范围写明工作区＝主检出"
has "$D/收尾.md" "你起在主检出里" "收尾 身份句写明起在主检出"

# 派活说明格式两处
P="团队/派活说明格式.md"
has "$P" "SP：文书／计划／实施／审查／收尾" "派活说明格式 角色段含 SP 五角色"
has "$P" "SP 各角色默认档" "派活说明格式 含「SP 各角色默认档」行"
for r in 文书 计划 计划审查 实施 任务审查 终审 收尾; do has "$P" "$r" "派活说明格式 模型档行列出「$r」"; done

# 交叉引用：任务书提到的技能名、模板与脚本路径实存
for x in \
  .claude/skills/subagent-driven-development/implementer-prompt.md \
  .claude/skills/subagent-driven-development/task-reviewer-prompt.md \
  .claude/skills/subagent-driven-development/re-review-prompt.md \
  .claude/skills/subagent-driven-development/scripts/task-brief \
  .claude/skills/subagent-driven-development/scripts/review-package \
  .claude/skills/subagent-driven-development/references/final-review.md \
  .claude/skills/subagent-driven-development/references/fix-loop.md \
  .claude/skills/subagent-driven-development/references/cannot-verify.md \
  .claude/skills/brainstorming/builder-check-prompt.md \
  .claude/skills/requesting-code-review/code-reviewer.md \
  .claude/skills/executing-plans/SKILL.md \
  .claude/skills/test-driven-development/SKILL.md \
  .claude/skills/verification-before-completion/SKILL.md \
  .claude/skills/writing-plans/SKILL.md \
  .claude/skills/finishing-a-development-branch/SKILL.md \
  templates/计划模板.md templates/设计稿检查单.md templates/任务卡.md \
  templates/交接卡.md templates/问题登记卡.md templates/决策卡.md; do
  [ -f "$x" ] && ok "实存 $x" || bad "缺 $x"
done

# P6（库主 2026-12-21 指示本批顺手改）：BMAD 四份「项目根」首行与 SP 五份逐字一致；BMAD-建造 输入行不再说主检出；
# 四份相对基点的新增行数封顶（规划／切片／点票收尾各 1 行，建造 2 行）——证明措辞修订之外零改动
# （numstat 一行改记「加 1 删 1」，只数新增列；加删相加会把一行改动数成 2——2026-12-21 自纠）
family="项目根：<项目根>（由调度在派活说明里填绝对路径，正斜杠；工作区是它的 Orca 工作树，路径与分支见派活说明「二、项目与边界」）"
# 2026-12-22 回看批（回看卡二.18）：BMAD-点票收尾再改两行（技能行去「删分支」、步骤 5 改留置），封顶 2→3
# 2026-12-31 并行批（设计稿 v1.0 契约影响面）：建造步骤 1 认票分支（封顶 2→3）；点票收尾加输入用途一行、新第 7 步、报告行改号加取证句（封顶 3→6）
declare -A cap=([BMAD-规划]=1 [BMAD-切片]=1 [BMAD-建造]=3 [BMAD-点票收尾]=6)
for b in BMAD-规划 BMAD-切片 BMAD-建造 BMAD-点票收尾; do
  f="$D/$b.md"
  first=$(grep -A1 "^## 写入范围" "$f" | sed -n '2p' | tr -d '\r')
  [ "$first" = "$family" ] && ok "$b 写入范围首行与 SP 五份逐字一致" || bad "$b 写入范围首行逐字"
  ns=$(git diff --numstat "$BASE" -- "$f" | awk '{print $1}')
  [ "${ns:-0}" -eq "${cap[$b]}" ] && ok "$b 相对基点新增 ${ns:-0} 行＝封顶 ${cap[$b]}" || bad "$b 相对基点新增 ${ns:-0} 行，应为 ${cap[$b]}"
done
has "$D/BMAD-建造.md" "工作区（Orca 工作树上的 epic 分支）" "BMAD-建造 输入行改口径"
c=$(awk '{gsub(/[；。]/,"\n"); print}' "$D/BMAD-建造.md" | grep -c "主检出")
[ "$c" -eq 0 ] && ok "BMAD-建造 按句排查「主检出」0 处" || bad "BMAD-建造 残留「主检出」$c 句"

# 范围受限复审后的修订（2026-12-21）：首派核对、终审不出包、报告溢出出口、合并前核基分支
has "$D/文书.md" "由本次启动创建" "文书 首派（分支尚未存在）时的核对写法"
has "$D/文书.md" "报告：工作树路径与分支名" "文书 报告含工作树路径与分支名"
has "$D/实施.md" "由本次启动创建" "实施 首派（非计划通道）时的分支核对写法"
has "$D/审查.md" "终审不出审查包文件" "审查 终审输入写明不出审查包文件"
grep -qF "全分支审查包" "$D/审查.md" && bad "审查 残留旧说法「全分支审查包」" || ok "审查 无「全分支审查包」"
has "$D/审查.md" "压行交回的以位置＋问题为准" "审查 完成判据与压行出口相容"
has "$D/审查.md" "压成 1 行仍放不下" "审查 Critical／Important 超限出口"
has "$D/收尾.md" "先核对该目录当前分支＝基分支" "收尾 合并前核对基分支所在目录的当前分支"

# 停点①两项裁定落盘（库主 2026-12-21：「收尾走甲，BMAD 那句补上」）
has "$D/收尾.md" "报「留置」" "收尾 清理步按甲口径报留置"
grep -qF 'git worktree remove <路径>' "$D/收尾.md" && bad "收尾 残留自删工作树的指令" || ok "收尾 无自删工作树指令"
has "$D/收尾.md" "Orca 工作树与需求分支不删" "收尾 禁区含工作树与需求分支不删"
has "$D/BMAD-点票收尾.md" "动工作树以外目录的唯一例外" "BMAD-点票收尾 合并步的授权句"
has "$D/BMAD-点票收尾.md" "先核对该目录当前分支＝基分支" "BMAD-点票收尾 合并前核对基分支所在目录"
has "$D/计划.md" "库主清工作树" "计划 工作区例外项的补偿按甲口径写"
grep -qF "收尾工人清理" "$D/计划.md" && bad "计划 工作区例外项仍写收尾工人清理" || ok "计划 无「收尾工人清理」"

# 回看批（2026-12-22，库主「裁定项按你建议执行」；任务卡/2026-12-22-SP冒烟回看.md）
has "$D/收尾.md" '`git merge --no-ff <需求分支>`' "收尾 合并用 --no-ff（回看卡二.6）"
has "$D/收尾.md" "调度必填——缺了就停下报告" "收尾 测试命令必填（回看卡二.6）"
has "$D/收尾.md" "核对过每一处状态句" "收尾 入口内容定稿前重读入口全文（回看卡二.14）"
has "$D/收尾.md" "归库主在 Orca 里做" "收尾 工作树与分支归库主清（回看卡二.6）"
has "$D/收尾.md" "先核对那里的 HEAD＝派活说明给的 tip" "收尾 合并前测试先核对需求分支 tip"
has "$D/BMAD-点票收尾.md" "合回后不删 epic 分支与 Orca 工作树" "BMAD-点票收尾 合回后不删分支（回看卡二.18）"
grep -qF "、删分支" "$D/BMAD-点票收尾.md" && bad "BMAD-点票收尾 残留「删分支」" || ok "BMAD-点票收尾 无「删分支」"
# 2026-12-31 并行批（设计稿 v1.0 契约影响面·O11，决策卡.md 已决事项 59）：BMAD 加第五份任务书「审查」——只在票级并行的 epic 全部并入后做全分支终审
f="$D/BMAD-审查.md"
if [ -f "$f" ]; then
  [ "$(head -1 "$f" | tr -d '\r')" = "# 角色任务书：BMAD-审查（工人）" ] && ok "BMAD-审查 首行逐字" || bad "BMAD-审查 首行逐字"
  has "$f" "> 本任务书随派活说明第三段全文附上；工人开工先读派活说明、本任务书与项目 AGENTS.md。" "BMAD-审查 引用行逐字"
  got=$(grep "^## " "$f" | tr -d '\r')
  [ "$got" = "$exp" ] && ok "BMAD-审查 八节标题 8/8 按序且无多余二级节" || bad "BMAD-审查 八节标题"
  first=$(grep -A1 "^## 写入范围" "$f" | sed -n '2p' | tr -d '\r')
  [ "$first" = "$family" ] && ok "BMAD-审查 写入范围首行与 SP 五份逐字一致" || bad "BMAD-审查 写入范围首行逐字"
  lines=$(wc -l < "$f")
  [ "$lines" -le 80 ] && ok "BMAD-审查 体量 $lines 行 ≤80" || bad "BMAD-审查 体量 $lines 行"
  [ "$(tr -cd '\r' < "$f" | wc -c)" -eq 0 ] && ok "BMAD-审查 零回车符" || bad "BMAD-审查 含回车符"
  for p in "零发现" "合并前必须修" "跨票" "git rev-parse HEAD" '不调 `bmad-code-review`' "未取到"; do has "$f" "$p" "BMAD-审查 含「$p」"; done
else
  bad "BMAD-审查 缺文件 $f"
fi
has "团队/派活说明格式.md" "固定项全文＋项目项" "派活说明格式 禁止清单栏写明固定项全文＋项目项（回看卡二.7）"
has "团队/派活说明格式.md" "新起会话必须全文附上，不得写沿用" "派活说明格式 新起会话不得写沿用（回看卡二.19）"
has "团队/接入步骤.md" "钉完档位要新开一个调度聊天才生效" "接入步骤 钉档后新开聊天（回看卡二.16）"
has "团队/接入步骤.md" "允许 16 条" "接入步骤 允许条数改 16（回看卡二.17）"
has "团队/接入步骤.md" "没有的话本机新检出（含 Orca 工人工作树）会被换成 CRLF" "接入步骤 前提含 .gitattributes（回看卡二.17）"
has "团队/接入步骤.md" "时，新建的 bot 首轮可能因为 Orca 的 GitHub 连接去找它" "接入步骤 已知限制含 gh 一句（回看卡二.17）"
has "团队/接入步骤.md" "按调度约定的「自检」节回报四元组" "接入步骤 自检节改为指针（回看卡二.1）"
grep -qF "自检四项" "团队/接入步骤.md" && bad "接入步骤 残留重复的自检清单" || ok "接入步骤 无重复的自检清单"
has "团队/README.md" "它自写的角色说明" "README 装法表 SOUL.md 说法校准（回看卡二.17）"

# 回看批独立审查处置（2026-12-22，全新上下文只读审查：Important 2、Minor 5）
has "$D/收尾.md" "工作树干净（不干净＝停下报告" "收尾 合并前测试先核对工作树干净（审查 Minor 1）"
has "$D/收尾.md" "以派活说明为授权" "收尾 跨目录跑测试有授权句（审查 Minor 1）"
has "团队/派活说明格式.md" "派「收尾」时本段另给" "派活说明格式 收尾附加字段（审查 Minor 3）"
has "$D/审查.md" "git 忽略的工作件目录下落取证日志除外" "审查 零写入与铁律 1 括注同口径（审查 Minor 2）"
has "团队/工人通用条款.md" "审查型工人加一条：只读，不改任何受版本管理的文件、不动 git 状态" "工人通用条款 审查加条同口径（审查 Minor 2）"
has "团队/README.md" "本仓库不再保管源文件" "README 不再保管 BMAD 定制源（审查 Important 1）"
grep -qF "BMAD定制" "团队/README.md" && bad "README 仍指向已删除的 BMAD定制/ 源" || ok "README 无 BMAD定制/ 源行"

# 实施任务书的辅助脚本路径（2026-12-22，库主「改。」；回流材料卡批件一更正：相对写法在本项目实施任务书、
# 不在方法库计划模板——冒烟 Task 1 的实施工人找不到脚本、自出等价审查包）。原先钉旧写法的两条检查
# （实施 含 scripts/task-brief、scripts/review-package）钉的是错的写法，换成下面七条
has "$D/实施.md" ".claude/skills/subagent-driven-development/scripts/" "实施 写明辅助脚本的真实位置（批件一更正）"
has "$D/实施.md" "不按相对路径找" "实施 明说不按相对路径找（批件一更正）"
has "$D/实施.md" "脚本绝对路径也没给就停下报告，不猜路径" "实施 脚本路径没给时停下报告（批件一更正）"
has "$D/实施.md" "绝对路径见派活说明" "实施 出审查包一步用派活说明给的绝对路径（批件一更正）"
has "$D/实施.md" "辅助脚本绝对路径" "实施 输入清单列辅助脚本绝对路径（批件一更正）"
c=$(grep -c -F -e '`scripts/task-brief' -e '`scripts/review-package' "$D/实施.md")
[ "$c" -eq 0 ] && ok "实施 无裸相对路径（反引号后直接跟 scripts/脚本名）" || bad "实施 残留裸相对路径 $c 行"
has "团队/派活说明格式.md" "派「实施」时本段另给（必填）：辅助脚本" "派活说明格式 实施附加字段含辅助脚本绝对路径（批件一更正）"
# 本批独立审查处置（2026-12-22，全新上下文只读审查：三条 Minor，全部随批改掉）
has "$D/实施.md" '用 `bash <绝对路径>' "实施 写明用 bash 跑脚本（审查 Minor 1）"
has "$D/实施.md" "内联等价做整份计划时没有任务号，直接读计划" "实施 内联等价下简报兜底的说法（审查 Minor 3）"
has "$D/实施.md" "计划路径、基点、HEAD 按派活说明" "实施 出审查包一句列全三个参数来源（审查 Minor 2）"

echo "SUMMARY pass=$pass fail=$fail"
[ "$fail" -eq 0 ]
