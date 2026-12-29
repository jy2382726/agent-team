#!/usr/bin/env bash
# S3 回看批（2026-12-24，库主批 A–D）验证脚本（入库件，2026-12-27 起在 tools/）
# 覆盖：团队/接入材料/settings.dispatch.json、团队/工人通用条款.md、团队/README.md、团队/接入步骤.md、打包脚本的 description
# 调度约定.md 的内容钉自 2026-12-26 条文分层批起大幅退役：原先钉它的 sp-t2-verify.sh 已移入 retired/，现由 sp-layering-verify.sh 钉铁律哈希与结构（见 retired/README.md）。用法：bash sp-s3retro-verify.sh <仓库根> <verify目录>
set -u
ROOT="${1:?usage: sp-s3retro-verify.sh <repo-root> <verify-dir>}"
VD="${2:?verify dir}"
cd "$ROOT" || exit 2
fail=0; pass=0
ok() { echo "PASS  $1"; pass=$((pass+1)); }
bad() { echo "FAIL  $1"; fail=$((fail+1)); }
has() { grep -qF -- "$2" "$1" && ok "$3" || bad "$3"; }
S="团队/接入材料/settings.dispatch.json"
W="团队/工人通用条款.md"
R="团队/README.md"
J="团队/接入步骤.md"

# ---- settings.dispatch.json：结构、规则在位、匹配语义（判定在 Python 里做，输出只有 PASS/FAIL 行）----
OUT=$(python -X utf8 -I - "$S" <<'PY'
import io, json, re, sys

raw = io.open(sys.argv[1], encoding="utf-8").read()
try:
    d = json.loads(raw)
except ValueError as e:
    print("FAIL  settings.dispatch.json 不是合法 JSON：%s" % e)
    sys.exit(0)


def say(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)


p = d.get("permissions", {})
allow, deny, ask = p.get("allow", []), p.get("deny", []), p.get("ask", [])
say(sorted(d) == ["permissions"], "顶层只有 permissions 键")
say(sorted(p) == ["allow", "ask", "deny"], "permissions 下只有 allow、ask、deny")
say(len(allow) == len(set(allow)) and len(deny) == len(set(deny)) and len(ask) == len(set(ask)), "三张清单内无重复条目")
want_deny = ["Bash(git push)", "Bash(git push *)", "Bash(git reset --hard *)", "Bash(git rebase *)", "Bash(git filter-branch *)",
             "Bash(uv add *)", "Bash(uv remove *)", "Bash(uv pip *)", "Bash(uv run --with *)", "Bash(pip install *)",
             "Bash(pip3 install *)", "Bash(python -m pip install *)", "Bash(npm install *)", "Bash(npm i *)", "Bash(pnpm add *)",
             "Bash(pnpm install *)",
             "Edit(~/orca/workspaces/**)", "Edit(./.claude/**)", "Bash(git * push*)", "Edit(./SOUL.md)", "Edit(./skills/agent-team-dispatch/**)",
             "Bash(uv lock*)"]
say(deny == want_deny, "deny 恰为原有 16 条命令拒绝＋2 条编辑拒绝＋1 条推送（2026-12-25 档位批与最小补法批加）＋2 条不许编辑自己的约定件（2026-12-26 回看追加批加）＋1 条 uv lock*（2026-12-29 场一回看批加）、逐条相同（%d 条）" % len(deny))
want_ask = ["Bash(git -c *)", "Bash(git * -c *)", "Bash(git * --config-env*)", "Bash(git * --exec-path*)", "Bash(git * ext::*)",
            "Bash(git * --output*)", "Bash(git * commit*)", "Bash(git * merge *)", "Bash(git * push*)", "Bash(git * pull*)",
            "Bash(git * fetch*)", "Bash(git * checkout*)", "Bash(git * switch*)", "Bash(git * restore*)", "Bash(git * reset*)",
            "Bash(git * rebase*)", "Bash(git * stash*)", "Bash(git * add*)", "Bash(git * rm *)", "Bash(git * mv *)",
            "Bash(git * apply*)", "Bash(git * cherry-pick*)", "Bash(git * revert*)", "Bash(git * clean*)", "Bash(git * config*)",
            "Bash(git * worktree *)", "Bash(git branch*)", "Bash(git * branch*)"]
say(ask == want_ask, "ask 恰为 28 条：配置执行入口、--output、git 写动词、git branch 两条（实得 %d 条）" % len(ask))
# Claude Code 文档：尾部通配符顺带匹配不带参数的命令，仅当它是该规则唯一的通配符——所以 diff／log／ls-files 两种写法各一条
new = ["Bash(git -C * status*)", "Bash(git -C * rev-parse*)", "Bash(git -C * log)", "Bash(git -C * log *)",
       "Bash(git -C * diff)", "Bash(git -C * diff *)", "Bash(git -C * merge-base *)", "Bash(git -C * ls-files)", "Bash(git -C * ls-files *)",
       "Bash(orca worktree ps*)", "Bash(orca bot work list*)", "Bash(orca automations list*)", "Bash(orca bot chats *)",
       "Bash(date)", "Bash(date +*)", "Bash(date '+*)", "Bash(date \"+*)", "Bash(sha256sum *)", "Bash(cut *)",
       "Read(~/orca/workspaces/**)", "Read(~/AppData/Local/Temp/orca-*)", "Edit(~/AppData/Local/Temp/orca-*)"]
miss = [r for r in new if r not in allow]
say(not miss, "新增 22 条放行规则逐条在位（缺 %d 条）" % len(miss))
say(len(allow) == 46, "allow 共 46 条（原 24＋新 22；实得 %d）" % len(allow))
two = [re.match(r"^Bash\(git -C \* (\S+) \*\)$", r) for r in allow]
no_bare = [m.group(1) for m in two if m and m.group(1) != "merge-base" and "Bash(git -C * %s)" % m.group(1) not in allow]
say(not no_bare, "带参数的 git -C 只读规则都配了不带参数的同款（缺：%s）" % no_bare)
READ_ONLY_GIT = ("status", "rev-parse", "log", "diff", "merge-base", "ls-files")
WRITE = ("commit", "merge", "push", "checkout", "switch", "rebase", "clean", "stash", "restore", "apply", "reset",
         " rm ", " mv ", "cp ", "tee", "install", "add ", "touch", "sed -i", ">")
bad_rules = []
for r in allow:
    m = re.match(r"^Bash\((.*)\)$", r)
    if not m:
        continue
    c = m.group(1)
    if c.startswith("git -C * "):
        if c[len("git -C * "):].rstrip("*").strip() not in READ_ONLY_GIT:
            bad_rules.append(r)
        continue
    low = " " + c + " "
    if any(w in low for w in WRITE):
        bad_rules.append(r)
say(not bad_rules, "放行清单的规则文本里没有写动作（可疑：%s）" % bad_rules[:3])
say(not [r for r in allow if " -c " in r or "--output" in r], "放行清单不含 -c 与 --output（夹带配置执行、借只读子命令写文件）")
say([r for r in allow if r.startswith("Bash(orca bot work")] == ["Bash(orca bot work list*)"],
    "orca bot work 只放行 list（forget 会改状态）")
say([r for r in allow if r.startswith("Bash(date")] == ["Bash(date)", "Bash(date +*)", "Bash(date '+*)", "Bash(date \"+*)"],
    "date 只放行不带参数与带 + 格式串的写法（-s 能改时钟）")
ro = sorted(r for r in allow if r.startswith("Read("))
ed = [r for r in allow if r.startswith(("Edit(", "Write("))]
say(ro == sorted(["Read(~/orca/workspaces/**)", "Read(~/AppData/Local/Temp/orca-*)"]), "Read 规则恰两条：Orca 工作树与临时目录抄件")
say(ed == ["Edit(~/AppData/Local/Temp/orca-*)"], "Edit 规则恰一条、只对临时目录抄件（%s）" % ed)
say("additionalDirectories" not in raw, "不含 additionalDirectories（那会让调度改项目文件也自动放行）")
say(not [r for r in allow if "//" in r], "通用源文件不含项目专属的绝对路径规则（项目那一行接入时另加）")

# ---- 匹配语义模拟：按官方文档（* 匹配任意文本含空格；求值次序 拒绝→先问→放行；复合命令每个子命令都要过）----
# 这是文档语义的模型，不是 Claude Code 真匹配器的实测；实效留待下一场开跑前实测。
def rx(body):
    return re.compile("^" + "".join(".*" if ch == "*" else re.escape(ch) for ch in body) + "$")


def hit(body, cmd):
    # 尾部「空格＋*」且是唯一通配符时，也匹配不带参数的裸命令
    if body.endswith(" *") and body.count("*") == 1 and cmd == body[:-2]:
        return True
    return rx(body).match(cmd) is not None


def bodies(rules):
    return [r[len("Bash("):-1] for r in rules if r.startswith("Bash(") and r.endswith(")")]


def outcome(cmd):
    out = []
    for part in re.split(r"&&|\|\||;|\||\n", cmd):
        part = part.strip()
        if not part:
            continue
        if any(hit(b, part) for b in bodies(deny)):
            out.append("拒绝")
        elif any(hit(b, part) for b in bodies(ask)):
            out.append("先问")
        elif any(hit(b, part) for b in bodies(allow)):
            out.append("放行")
        else:
            out.append("未命中")
    return out


W_ = "git -C 'C:/Users/jy238/orca/workspaces/session-meter/featherduster' "
FREE = [
    W_ + "rev-parse --abbrev-ref HEAD && " + W_ + "rev-parse --short HEAD && " + W_ + "status --porcelain",
    W_ + "diff", W_ + "diff --stat 817cdb6..6bbb685", W_ + "log", W_ + "log --oneline -n 20",
    W_ + "ls-files", W_ + "merge-base main HEAD", W_ + "rev-parse HEAD", W_ + "status",
    "git -C 'E:/AIProject/session-meter' status --short", "git status", "git status --porcelain",
    "git show --stat --oneline 06ede71", "git diff --stat", "git log --oneline -n 5", "git rev-parse --short HEAD",
    "date", "date '+%Y-%m-%d %H:%M'", "date +%s", "date \"+%Y-%m-%d\"", "orca bot work list", "orca worktree ps --since 2h",
    "orca automations list", "orca bot chats",
    "sha256sum 'C:/Users/jy238/.orca/bots/session-meter/派活/x.md'", "cut -c1-80 out.txt",
]
ASK = [
    "git -C x commit -m \"fix status display\"", "git -C x merge feature-json-log",
    "git -C x commit -m \"update changelog log\"", "git -C x stash save 'wip log'", "git -C x add 'status report.md'",
    "git -C x -c core.fsmonitor=evil status", "git -c core.fsmonitor=evil status", "git -C x --config-env=core.x=y status",
    "git -C x diff --output=/e/AIProject/session-meter/README.md", "git diff --output=out.md", "git log --output=x",
    "git -C x checkout -b status-report", "git -C x switch status", "git -C x reset --hard HEAD~1", "git -C x stash",
    "git -C x config user.name x", "git -C x --exec-path=/tmp/evil status", "git -C x ls-remote ext::sh -c 'evil' status",
    "git -C x worktree remove y", "git -C x clean -fd", "git -C x checkout status",
    # git branch 整个子命令进先问（2026-12-25 档位批）：两条规则各管一类写法，删、改名、新建、只读查询一并问到
    "git branch --show-current", "git branch", "git branch -D merged", "git branch new-feature", "git branch -m old new",
    "git -C x branch --show-current", "git -C x branch -D merged",
]
NOT_ALLOWED = [
    "orca bot work forget", "rm -f 'C:/Users/jy238/AppData/Local/Temp/orca-x.md'", "ls -l 'C:/Users/jy238/AppData/Local/Temp/orca-x.md'", "date -s '2026-01-01'",
    "orca orchestration --help", "git worktree list", "git -C x show --stat HEAD",
    "git push", "git push origin main", "git -C x commit -m x", "git -C x add -A", "git -C x tag v1", "git -C x branch -D merged",
    "git worktree remove x", "git commit -m x", "git remote -v",
]
not_free = [c for c in FREE if any(o != "放行" for o in outcome(c))]
say(not not_free, "匹配语义模拟：应免提示的 %d 条全部命中放行（不符：%s）" % (len(FREE), not_free[:3]))
not_asked = [c for c in ASK if "放行" in outcome(c) or "先问" not in outcome(c)]
say(not not_asked, "匹配语义模拟：应先问的 %d 条无一静默放行（不符：%s）" % (len(ASK), not_asked[:3]))
# 2026-12-25 最小补法批（决策卡 36(a)）：推送进拒绝清单——`-C`、`-c` 等写法由新加的 git * push* 拦，裸写法由原有两条拦
DENIED = ["git -C x push origin status", "git -c a=b push", "git push", "git push origin main", "git --git-dir=y push --force"]
not_denied = [c for c in DENIED if any(o != "拒绝" for o in outcome(c))]
say(not not_denied, "匹配语义模拟：推送的 %d 种写法全部命中拒绝（不符：%s）" % (len(DENIED), not_denied[:3]))
not_touched = [c for c in ("git -C x ls-remote origin", "git -C x fetch", "git -C x remote -v") if "拒绝" in outcome(c)]
say(not not_touched, "匹配语义模拟：推送规则不碰只读写法（误拒：%s）" % not_touched[:3])
save_d = deny[:]
had_push_rule = "Bash(git * push*)" in deny
if had_push_rule:
    deny.remove("Bash(git * push*)")
fell = [c for c in DENIED if "拒绝" not in outcome(c)]
deny[:] = save_d
say(had_push_rule and fell == ["git -C x push origin status", "git -c a=b push", "git --git-dir=y push --force"],
    "匹配语义模拟的非空过对照：拿掉 git * push* 后，三种带全局选项的推送写法不再被拒、落回先问（%d 条）" % len(fell))
# 2026-12-29 场一回看批（决策卡.md 已决事项 53 ②）：uv lock* 进拒绝清单——场一工人跑的那条复合命令，第一段必须被拒
UV = ["uv lock --upgrade-package pytest && uv sync && uv run pytest --version", "uv lock"]
uv_bad = [c for c in UV if outcome(c)[0] != "拒绝"]
say(not uv_bad, "匹配语义模拟：uv lock 的写法命中拒绝（场一那条复合命令的第一段被拒；不符：%s）" % uv_bad)
save_u = deny[:]
had_uv = "Bash(uv lock*)" in deny
if had_uv:
    deny.remove("Bash(uv lock*)")
fell_u = [c for c in UV if "拒绝" not in outcome(c)]
deny[:] = save_u
say(had_uv and fell_u == UV, "匹配语义模拟的非空过对照：拿掉 uv lock* 后，场一那条命令的每一段都不再被拒（%d 条）" % len(fell_u))
leaked = [c for c in NOT_ALLOWED if "放行" in outcome(c)]
say(not leaked, "匹配语义模拟：不应放行的 %d 条无一放行（放行了：%s）" % (len(NOT_ALLOWED), leaked[:3]))
# 已知残余（不计通过失败，每次打印提醒）：只读词恰好是参数里一个独立的词时仍会被放行——规则不是安全边界
known = [c for c in ("git -C x tag log", "git -C x branch status", "git -C x notes add x status") if "放行" in outcome(c)]
print("INFO  已知残余（本批规则的固有缺口，下列拼法按模拟仍会被放行）：%s" % known)
# 旧规则 git branch * 曾连带放行建分支（S3 回看时记为已知残余）：2026-12-25 档位批起先问两条盖住，这里钉住它不再漏
old_gap = [c for c in ("git branch -D merged", "git branch new-feature", "git branch -m old new") if "先问" not in outcome(c)]
say(not old_gap, "匹配语义模拟：旧规则 git branch * 连带放行建分支的缺口已被先问盖住（仍漏：%s）" % old_gap)
# 反向对照：把四条先问规则拿掉，模拟必须报出静默放行——否则说明模拟本身是空过
save = ask[:]
for gone in ("Bash(git * commit*)", "Bash(git * -c *)", "Bash(git * --output*)", "Bash(git branch*)"):
    ask.remove(gone)
leaky = [c for c in ASK if "放行" in outcome(c)]
ask[:] = save
say(len(leaky) >= 4 and "git branch -D merged" in leaky,
    "匹配语义模拟的非空过对照：拿掉四条先问规则后静默放行 %d 条（应 ≥4，且含 git branch -D merged）" % len(leaky))
PY
)
printf '%s\n' "$OUT"
# 探针段异常退出＝没跑完的检查不算通过（2026-12-25 在档位批脚本上踩过：崩溃后汇总行仍是大片通过）
grep -qE "^(Traceback|[A-Za-z]*Error)" <<< "$OUT" && bad "规则探针段异常退出（下列检查没跑完）：$(grep -E "^(Traceback|[A-Za-z]*Error)" <<< "$OUT" | tr '\n' ' ')"
while IFS= read -r line; do
  case "$line" in PASS*) pass=$((pass+1));; FAIL*) fail=$((fail+1));; esac
done <<< "$OUT"

# ---- 工人通用条款（B） ----
has "$W" "六条：" "通用条款仍称六条（没有加成七条）"
n=$(grep -cE '^[0-9]+\. ' "$W")
[ "$n" -eq 6 ] && ok "带编号的条目恰 6 条" || bad "带编号的条目 $n 条"
has "$W" "命令单条发——免提示清单里的命令单独成行" "第 6 条 命令单条发（S3 回看卡二.3）"
has "$W" "不加环境变量前缀、不与别的命令拼接" "第 6 条 不加环境变量前缀、不拼接"
has "$W" "要留日志，另发一条带重定向的命令（\`命令 > 日志路径\`），那一条弹了由调度代批" "第 6 条 留日志另发一条，并写明那一条由调度代批"
grep -qF "命令尽量单条" "$W" && bad "第 6 条 仍是旧的「尽量单条」" || ok "第 6 条 旧的「尽量单条」已去掉"
has "$W" "审查型工人加一条：只读" "审查型工人加的那句仍在"
[ "$(tr -cd '\r' < "$W" | wc -c)" -eq 0 ] && ok "通用条款零回车符" || bad "通用条款含回车符"
# ---- README（A、C；2026-12-25 档位批改了措辞：按项目加两行、装后核对三行） ----
has "$R" "另按项目加两行" "装法表写明项目专属的读规则与拒绝规则另加两行（A）"
has "$R" "读与写系统临时目录" "装法表写明临时目录那条含写（全批唯一的非只读放行，要对得上账）"
has "$R" "\`date +…\`、\`sha256sum\`、\`cut\`" "装法表列齐 date、sha256sum、cut"
has "$R" "**先问**：git 的写动作" "装法表写明先问清单"
has "$R" "「调度免提示规则的边界」" "装法表指向边界一节"
has "$R" "代批权限、自检时必读" "技能描述样例含「自检」（C）"
has "$R" "是**并入、不是覆盖**" "重装一节写明调度设置件与 SOUL.md 并入不覆盖（项目行与已填项目名留着）"
has "$R" "装完核一眼这三行还在" "重装一节写明装后核对这三行（项目名、读规则、拒绝规则）"
# ---- 接入步骤（A；2026-12-25 档位批改了措辞） ----
has "$J" 'Read(//<盘符小写>/<项目根路径>/**)' "第 5 步 给出项目专属读规则的写法"
has "$J" '项目在家目录下时写 `~/<项目根路径>`' "第 5 步 给出家目录下的写法"
has "$J" "两行写法的实效都没实测过" "第 5 步 写明项目行写法未实测"
has "$J" "不要用「附加工作目录」代替" "第 5 步 写明不用附加工作目录"
has "$J" "### 调度免提示规则的边界" "边界一节在位"
has "$J" "规则不是安全边界：兜底仍是调度不写目标仓库的铁律、代批与事后对账" "边界一节写明兜底"
has "$J" "按「命令里含这个词」匹配" "边界一节写明中间通配符的含义"
has "$J" 'commit -m "fix diff engine"' "边界一节的举例能真的命中中间通配符规则（复审 Minor 1）"
has "$J" "仍会弹库主的只有三类" "边界一节写明会弹库主的命令只是举例（复审 Minor 3；2026-12-25 起按接受编辑档分述）"
has "$J" "规则与档位一样只对新开的聊天生效" "边界一节写明规则只对新开聊天生效"
has "$J" '留着但不再起作用——先问先于放行' "边界一节写明放行里的 git branch * 不再起作用（2026-12-25 起进先问）"
grep -qF "只读 git（" "$R" && bad "装法表仍把 git branch * 归进「只读 git」" || ok "装法表没有把 git branch * 说成只读"
# ---- 打包脚本的 description ----
n=$(grep -cF "派活、对账、处理停点、代批权限、自检时必读" "$VD/sp-bot-pack.py")
[ "$n" -eq 2 ] && ok "打包脚本两处 description 同改（$n 处）" || bad "打包脚本 description 应两处，实得 $n 处"
echo "SUMMARY pass=$pass fail=$fail"
[ "$fail" -eq 0 ]
