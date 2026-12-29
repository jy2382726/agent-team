#!/usr/bin/env bash
# 档位修复批（2026-12-25，库主裁定「其它问题按你的建议做」，决策卡.md 已决事项 35）验证脚本（入库件，2026-12-27 起在 tools/）
# 覆盖：两份权限规则相对基点的增量与路径规则探针、接入步骤、README、计划任务书第 4 步、设计稿追记、参数卡。
# 2026-12-25 追加两件并批：自检第 4 项可直接读档位字段并补定位提示（决策卡 38）；项目规则件（工人侧）补 Bash(git * push*)、与调度件对称（决策卡 39）。
# 2026-12-26 条文分层：钉 调度约定 的 26 条内容钉与结构钉退役（设计稿 附六；约定只核「装进去的与源头一致」与字数预算，铁律逐字钉与结构钉见 sp-layering-verify.sh）。末尾零回车符循环加 操作手册.md。
# 用法：bash sp-fullaccess-verify.sh <仓库根> <基点提交> <库根，取 templates/计划模板.md 的同句比对；给 - 表示跳过>
set -u
ROOT="${1:?usage: sp-fullaccess-verify.sh <repo-root> <base-sha> <lib-root|->}"
BASE="${2:?base sha}"
LIB="${3:?lib root or -}"
cd "$ROOT" || exit 2
fail=0; pass=0
ok() { echo "PASS  $1"; pass=$((pass+1)); }
bad() { echo "FAIL  $1"; fail=$((fail+1)); }
has() { grep -qF -- "$2" "$1" && ok "$3" || bad "$3"; }
S="团队/接入材料/settings.dispatch.json"
P="团队/接入材料/settings.permissions.json"
C="团队/调度约定.md"
J="团队/接入步骤.md"
R="团队/README.md"
B="团队/角色任务书/计划.md"
D="superpowers/design/2026-12-17-Orca调度bot与按角色派工-设计稿.md"

# ---- 两份规则文件：相对基点的增量恰为批准的条目；路径规则与先问规则的匹配语义模拟（判定在 Python 里做，输出只有 PASS/FAIL/INFO 行）----
OUT=$(python -X utf8 -I - "$S" "$P" "$BASE" <<'PY'
import io, json, re, subprocess, sys

D_SP, P_SP, BASE = sys.argv[1], sys.argv[2], sys.argv[3]


def say(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)


def load(path, rev=None):
    raw = subprocess.run(["git", "show", "%s:%s" % (rev, path)], capture_output=True).stdout.decode("utf-8") if rev \
        else io.open(path, encoding="utf-8").read()
    return json.loads(raw)["permissions"]


try:
    new_d, old_d = load(D_SP), load(D_SP, BASE)
    new_p, old_p = load(P_SP), load(P_SP, BASE)
except Exception as e:  # noqa: BLE001
    print("FAIL  两份规则文件读不出来或不是合法 JSON：%s" % e)
    sys.exit(0)

# ---- 增量恰为批准的条目（其余逐条、逐序不变）----
say(new_d["allow"] == old_d["allow"], "调度规则 allow 与基点逐条相同（%d 条）" % len(new_d["allow"]))
say(new_d["ask"][:len(old_d["ask"])] == old_d["ask"] and new_d["ask"][len(old_d["ask"]):] == ["Bash(git branch*)", "Bash(git * branch*)"],
    "调度规则 ask ＝基点 %d 条＋末尾 git branch 两条（共 %d 条）" % (len(old_d["ask"]), len(new_d["ask"])))
say(new_d["deny"][:len(old_d["deny"])] == old_d["deny"] and new_d["deny"][len(old_d["deny"]):] == ["Edit(~/orca/workspaces/**)", "Edit(./.claude/**)", "Bash(git * push*)", "Edit(./SOUL.md)", "Edit(./skills/agent-team-dispatch/**)", "Bash(uv lock*)"],
    "调度规则 deny ＝基点 %d 条＋末尾两条编辑拒绝、一条推送、两条不许编辑自己的约定件、一条 uv lock*（共 %d 条）" % (len(old_d["deny"]), len(new_d["deny"])))
say(new_p["allow"] == old_p["allow"], "项目规则 allow 与基点逐条相同（%d 条）" % len(new_p["allow"]))
say(new_p.get("ask", []) == old_p.get("ask", []), "项目规则 ask 与基点相同")
say(new_p["deny"][:len(old_p["deny"])] == old_p["deny"] and new_p["deny"][len(old_p["deny"]):] == ["Edit(./.claude/**)", "Bash(git * push*)", "Bash(uv lock*)"],
    "项目规则 deny ＝基点 %d 条＋末尾一条编辑拒绝、一条推送、一条 uv lock*（共 %d 条）" % (len(old_p["deny"]), len(new_p["deny"])))
for name, rules in (("调度规则", sum(new_d.values(), [])), ("项目规则", sum(new_p.values(), []))):
    say(not [r for r in rules if "**/.claude" in r or "claude/projects" in r], "%s里没有匹配任意位置的 .claude 规则、没有碰 ~/.claude/projects 的规则" % name)

# ---- 路径规则匹配语义模拟（官方文档：// 绝对路径、~/ 家目录、./ 相对项目根；** 跨目录、* 不跨 /）----
# 这是文档语义的模型，不是 Claude Code 真匹配器的实测（盘符大小写怎么处理、反斜杠路径怎么归一都没验过）；实效留定档检查。
HOME = "c:/Users/jy238"
DISPATCH = HOME + "/.orca/bots/session-meter"
PROJECT = "e:/AIProject/session-meter"
WORKTREE = HOME + "/orca/workspaces/session-meter/featherduster"


def norm(p, root):
    p = p.replace("\\", "/")
    if re.match(r"^//[a-zA-Z]/", p):
        p = p[2].lower() + ":" + p[3:]
    if re.match(r"^[a-zA-Z]:/", p):
        p = p[0].lower() + p[1:]
    if p.startswith("~/"):
        p = HOME + p[1:]
    elif p.startswith("./"):
        p = root + p[1:]
    return p.rstrip("/")


def rx(body, root):
    b = norm(body, root)
    out, i = "", 0
    while i < len(b):
        if b.startswith("**", i):
            out += ".*"
            i += 2
        elif b[i] == "*":
            out += "[^/]*"
            i += 1
        else:
            out += re.escape(b[i])
            i += 1
    return re.compile("^" + out + "$")


def blocked(rules, path, root):
    for r in rules:
        m = re.match(r"^Edit\((.*)\)$", r)
        if m and rx(m.group(1), root).match(norm(path, root)):
            return True
    return False


PROJ_DENY = ["Edit(//e/AIProject/session-meter/**)"]
MEM = "c:/Users/jy238/.claude/projects/E--AIProject-session-meter/memory/MEMORY.md"
cases = [
    # (规则集, 项目根, 路径, 应否拦, 标签)
    (new_d["deny"], DISPATCH, DISPATCH + "/.claude/settings.json", True, "拦：调度用编辑工具改自己的 .claude/settings.json"),
    (new_d["deny"], DISPATCH, DISPATCH + "/.claude/rules/x.md", True, "拦：调度在 .claude/ 下新建文件"),
    (new_d["deny"], DISPATCH, MEM, False, "不拦：工人写自动记忆（~/.claude/projects/…/memory/）"),
    (new_d["deny"], DISPATCH, DISPATCH + "/台账/session-meter.md", False, "不拦：调度写自己的台账"),
    (new_d["deny"], DISPATCH, DISPATCH + "/skills/agent-team-dispatch/SKILL.md", True, "拦：调度经真路径改自己的 SKILL.md（2026-12-26 加的约定件规则）"),
    (new_d["deny"], DISPATCH, DISPATCH + "/skills/agent-team-dispatch/references/范式增补-SP.md", True, "拦：调度改自己的 references/ 下的约定件"),
    (new_d["deny"], DISPATCH, DISPATCH + "/SOUL.md", True, "拦：调度改自己的 SOUL.md"),
    (new_d["deny"], DISPATCH, "c:/Users/jy238/orca/workspaces/session-meter/featherduster/src/a.py", True, "拦：调度编辑 Orca 工作树里的文件"),
    (new_d["deny"], DISPATCH, "~/orca/workspaces/session-meter/featherduster/README.md", True, "拦：家目录写法的 Orca 工作树路径"),
    (new_d["deny"], DISPATCH, "c:/Users/jy238/.orca/bots/session-meter/台账/x.md", False, "不拦：~/.orca/bots 不在 ~/orca/workspaces 之下"),
    (new_d["deny"] + PROJ_DENY, DISPATCH, "E:/AIProject/session-meter/README.md", True, "拦：调度编辑目标项目里的文件"),
    (new_d["deny"] + PROJ_DENY, DISPATCH, "//e/AIProject/session-meter/a.py", True, "拦：规则形式的路径写法"),
    (new_d["deny"] + PROJ_DENY, DISPATCH, "E:/AIProject/agent-team/团队/README.md", False, "不拦：别的项目"),
    (new_d["deny"] + PROJ_DENY, DISPATCH, "E:/AIProject/session-meter-2/a.py", False, "不拦：名字相近的兄弟目录"),
    (new_p["deny"], PROJECT, PROJECT + "/.claude/settings.json", True, "拦：工人改项目 .claude/settings.json"),
    (new_p["deny"], PROJECT, PROJECT + "/.claude/skills/writing-plans/SKILL.md", True, "拦：工人改项目 .claude/skills/"),
    (new_p["deny"], PROJECT, MEM, False, "不拦：工人写自动记忆"),
    (new_p["deny"], PROJECT, PROJECT + "/src/session_meter/cli.py", False, "不拦：工人的正常写入面"),
    (new_p["deny"], PROJECT, "E:/AIProject/agent-team/.claude/settings.json", False, "不拦：别的项目的 .claude/"),
    (new_p["deny"], WORKTREE, WORKTREE + "/.claude/skills/writing-plans/SKILL.md", True, "拦：工人起在工作树里时相对工作树根"),
    (new_p["deny"], WORKTREE, WORKTREE + "/superpowers/plans/x.md", False, "不拦：工作树里的计划文件"),
]
for rules, root, path, want, label in cases:
    got = blocked(rules, path, root)
    say(got == want, "%s（模拟得 %s）" % (label, "拦" if got else "不拦"))
# 反向对照：把 .claude 那条写成匹配任意位置，「不拦自动记忆」两条必须翻成拦——否则说明上面的探针是空过
WRONG = ["Edit(**/.claude/**)" if r == "Edit(./.claude/**)" else r for r in new_d["deny"]]
flipped = [p for p in (MEM,) if blocked(WRONG, p, DISPATCH)]
say(len(flipped) == 1, "路径探针的非空过对照：换成 Edit(**/.claude/**) 后自动记忆路径被拦（%d/1）" % len(flipped))
say(not any(blocked([r], MEM, DISPATCH) for r in new_d["deny"]), "逐条看：调度拒绝清单里没有任何一条单独拦得到自动记忆路径")
say(not any(blocked([r], MEM, PROJECT) for r in new_p["deny"]), "逐条看：项目拒绝清单里没有任何一条单独拦得到自动记忆路径")

# ---- 先问规则 git branch 两条的匹配语义模拟（* 匹配任意文本含空格；尾部「空格＋*」且是唯一通配符时也匹配不带参数的裸命令）----
def hit(body, cmd):
    if body.endswith(" *") and body.count("*") == 1 and cmd == body[:-2]:
        return True
    return re.compile("^" + "".join(".*" if ch == "*" else re.escape(ch) for ch in body) + "$").match(cmd) is not None


# 2026-12-25 最小补法批（决策卡 36(a)）：推送的 `-C`、`-c` 等写法靠新加的 Bash(git * push*) 拦；裸 git push 与 git push … 由原有两条拦
PUSH = ["git -C x push origin main", "git -c a=b push", "git --git-dir=y push", "git push", "git push origin main", "git push --force", "git -C x push"]
PUSH_BODY = [r[len("Bash("):-1] for r in new_d["deny"] if "push" in r]
say(PUSH_BODY == ["git push", "git push *", "git * push*"], "拒绝清单里含 push 的规则恰三条（原两条＋新一条 git * push*，逐序）：%s" % PUSH_BODY)
say("Bash(git * push*)" in new_d["ask"], "先问清单原样留着（推送那条仍在先问里；拒绝先于先问，日常不起作用）")
for cmd in PUSH:
    say(any(hit(b, cmd) for b in PUSH_BODY), "推送写法被拒绝清单拦住：%s" % cmd)
for cmd in ("git -C x ls-remote origin", "git -C x fetch", "git -C x remote -v", "git -C x show-ref", "git -C x rev-parse --symbolic-full-name @{u}"):
    say(not any(hit(b, cmd) for b in PUSH_BODY), "推送规则不碰只读写法：%s" % cmd)
say(not any(hit(b, "git -C x push") for b in PUSH_BODY[:2]), "非空过对照：只靠原有两条时，git -C x push 拦不住——新加那条不是多余的")
# 2026-12-25 第二次审查 Minor：全串通配的误伤面——提交说明等文字里带 push 字样的命令也会命中
say(hit("git * push*", 'git commit -m "fix push bug"') and hit("git * push*", "git stash push") and not hit("git * push*", 'git commit -m "fix pulling"') and not hit("git * push*", "git stash"),
    "副作用照录（调度件）：提交说明里带 push 字样的命令与 git stash push 会命中，不带的不命中")
# 2026-12-25 库主「同意你的建议」（决策卡 39）：项目规则件（工人侧）也补一条 Bash(git * push*)，与调度件对称
PPUSH_BODY = [r[len("Bash("):-1] for r in new_p["deny"] if "push" in r]
say(PPUSH_BODY == ["git push", "git push *", "git * push*"], "项目规则：拒绝清单里含 push 的规则恰三条（原两条＋新一条 git * push*，逐序）：%s" % PPUSH_BODY)
for cmd in PUSH:
    say(any(hit(b, cmd) for b in PPUSH_BODY), "项目规则：推送写法被拒绝清单拦住：%s" % cmd)
say(not any(hit(b, "git -C x push") for b in PPUSH_BODY[:2]), "项目规则：非空过对照——只靠原有两条时，git -C x push 拦不住")
for cmd in ("git -C x ls-remote origin", "git -C x fetch", "git -C x remote -v", "git -C x show-ref"):
    say(not any(hit(b, cmd) for b in PPUSH_BODY), "项目规则：推送规则不碰只读写法：%s" % cmd)
say(PPUSH_BODY == PUSH_BODY, "项目规则与调度规则的推送三条逐条相同（两边对称）")
say(hit("git * push*", "git stash push -m x") and not hit("git * push*", "git stash") and not hit("git * push*", "git stash save x"),
    "副作用照录（项目件）：git stash push 被拒，git stash 与 git stash save 不受影响")
say(hit("git * push*", 'git commit -m "fix push bug"') and hit("git * push*", "git log --grep push") and not hit("git * push*", 'git commit -m "fix pulling"'),
    "误伤面照录（项目件）：提交说明等文字里带 push 字样的命令也会被拒，不带的不拒（第二次审查 Minor）")

# 2026-12-29 场一回看批（库主「都按你建议修改」，决策卡.md 已决事项 53 ②）：两侧拒绝清单各补一条 Bash(uv lock*)——
# 场一里工人跑 uv lock --upgrade-package pytest && uv sync && uv run pytest --version，判定是 accept/mode/config，没有任何规则拦
UV_DENIED = ["uv lock", "uv lock --upgrade-package pytest", "uv lock --upgrade", "uv lock --locked", "uv lock --check"]
UV_FREE = ["uv sync", "uv run pytest -q", "uv tree", "uv python list", "git diff --stat -- uv.lock"]
for uv_name, uv_rules in (("调度规则", new_d["deny"]), ("项目规则", new_p["deny"])):
    uv_bodies = [r[len("Bash("):-1] for r in uv_rules if r.startswith("Bash(uv ")]
    say(uv_bodies == [b for b in uv_bodies if b != "uv lock*"] + ["uv lock*"], "%s：uv 开头的拒绝规则里 uv lock* 恰一条、排在最后（%s）" % (uv_name, uv_bodies))
    all_bodies = [r[len("Bash("):-1] for r in uv_rules if r.startswith("Bash(")]
    say(all(any(hit(b, c) for b in all_bodies) for c in UV_DENIED), "%s：uv lock 的 %d 种写法全部被拒绝清单拦住（裸命令、升级单个包、全量升级、--locked、--check）" % (uv_name, len(UV_DENIED)))
    say(not any(hit("uv lock*", c) for c in UV_FREE), "%s：uv lock* 不碰起环境与只读核对（%s）" % (uv_name, UV_FREE))
    say(not any(hit(b, "uv lock --upgrade-package pytest") for b in all_bodies if b != "uv lock*"), "%s：非空过对照——拿掉 uv lock* 后，场一那条命令没有别的规则拦得住" % uv_name)
say(any(hit(r[len("Bash("):-1], c) for r in new_p["allow"] if r.startswith("Bash(") for c in ("uv sync", "uv run pytest -q")),
    "残余照录（项目件）：uv sync 与 uv run 仍在放行清单里——工人先改 pyproject.toml 再 uv sync 会顺带重锁，登记不修（决策卡.md 已决事项 53）")


B1, B2 = "git branch*", "git * branch*"
br = [r[len("Bash("):-1] for r in new_d["ask"] if "branch" in r]
say(br == [B1, B2], "先问清单里含 branch 的规则恰两条、逐字如断言所用（%s）" % br)
b1 = br[0] if len(br) > 0 else ""
b2 = br[1] if len(br) > 1 else ""
for cmd in ("git branch", "git branch -D merged", "git branch --show-current", "git branch -m old new", "git branch new-feature",
            "git branch -a", "git branch --delete x", "git branch -c a b", "git branch --unset-upstream"):
    say(hit(b1, cmd), "先问规则一命中：%s" % cmd)
for cmd in ("git -C x branch --show-current", "git -C x branch -D merged", "git -c core.x=y branch --show-current", "git --no-pager branch -a"):
    say(hit(b2, cmd), "先问规则二命中：%s" % cmd)
for cmd in ("git -C x rev-parse --abbrev-ref HEAD", "git -C x status --short", "git log --oneline", "git show-branch",
            "git -C x symbolic-ref --short HEAD", "git -C x ls-remote", "git tag -l", "git -C x worktree list"):
    say(not hit(b1, cmd) and not hit(b2, cmd), "两条先问规则都不碰：%s" % cmd)
print("INFO  已知过匹配（安全方向，多问不少问）：规则一按前缀匹配，git branch 后面接什么都问到，如 %s" % [c for c in ("git branching", "git branch-x") if hit(b1, c)])
say(not hit(b2, "git branch -D merged"), "两条缺一不可（一）：只留规则二时，git branch -D merged 命不中")
say(not hit(b1, "git -C x branch -D merged"), "两条缺一不可（二）：只留规则一时，git -C x branch -D merged 命不中")
PY
)
printf '%s\n' "$OUT"
# 探针段异常退出＝没跑完的检查不算通过：见到 Traceback 直接判失败（2026-12-25 首跑踩中：索引写错致探针段中途崩溃，汇总行仍是大片通过）
grep -qE "^(Traceback|[A-Za-z]*Error)" <<< "$OUT" && bad "规则探针段异常退出（下列检查没跑完）：$(grep -E "^(Traceback|[A-Za-z]*Error)" <<< "$OUT" | tr '\n' ' ')"
while IFS= read -r line; do
  case "$line" in PASS*) pass=$((pass+1));; FAIL*) fail=$((fail+1));; esac
done <<< "$OUT"

# ---- 接入步骤 ----
has "$J" '4. 权限钉「完全访问」' "第 4 步 钉「完全访问」"
has "$J" '落到 Claude Code 是跳过权限提示，会话记录里记作 `bypassPermissions`' "第 4 步 写明落到 Claude Code 的含义"
has "$J" '2026-12-25 起由「接受编辑」改定' "第 4 步 写明改定日期"
has "$J" '不是聊天窗口里的档位选择器' "第 4 步 写明钉在 bot 设置而不是聊天窗口"
has "$J" '「完全访问」档下工人通常没有提示可批，开关留着兜底' "第 4 步 编排开关留着兜底"
has "$J" '新钉或换钉后的第一个聊天先做下面「定档检查」四项，都对再提需求' "第 4 步 指向定档检查"
has "$J" '**按项目加两行**，同一个路径形式' "第 5 步 按项目加两行、同一路径形式"
has "$J" '`allow` 里一行读目标项目的规则（写法 `Read(//<盘符小写>/<项目根路径>/**)`，例：`Read(//e/AIProject/session-meter/**)`）' "第 5 步 给出读规则的通用写法与示例"
has "$J" '`deny` 里一行不许编辑目标项目的规则（写法 `Edit(//<盘符小写>/<项目根路径>/**)`，例：`Edit(//e/AIProject/session-meter/**)`）' "第 5 步 给出拒绝规则的通用写法与示例"
has "$J" '拒绝那一行**两个档位都要加**' "第 5 步 拒绝那一行两个档位都要加"
has "$J" '「完全访问」档下没有它，调度写目标项目不会提示任何人' "第 5 步 写明不加拒绝行的后果"
has "$J" '两行写法的实效都没实测过' "第 5 步 写明两行写法未实测"
has "$J" '拒绝 23 条' "权限规则 拒绝 23 条"
grep -qF '拒绝 22 条' "$J" && bad "权限规则仍写拒绝 22 条（少了 uv lock 那一条）" || ok "权限规则 不再写拒绝 22 条"
grep -qF '拒绝 21 条' "$J" && bad "权限规则仍写拒绝 21 条（少了项目件的推送一条）" || ok "权限规则 不再写拒绝 21 条"
# 2026-12-25 库主「同意你的建议」（决策卡 39）：项目规则件（工人侧）也补 Bash(git * push*)，与调度件对称
has "$J" '加 `Bash(git * push*)`——盖住 `git -C <路径> push` 这类带全局选项的写法、与调度件对称，2026-12-25 库主同意（决策卡.md 已决事项 39）' "权限规则 写明项目件的推送规则与来由"
has "$J" '由 `Bash(git * push*)` 盖住，套别名等别的写法仍不会被规则匹配（这条规则是全串通配：`git …` 命令里出现「 push」字样就命中——`git stash push`、提交说明里带 push 字样的提交命令都会被拒；方向是多拒不少拒）' "权限规则 写明项目件推送规则盖住的范围与副作用（含提交说明的误伤面）"
grep -qF '换一种写法的 `git push`（如 `git -C . push`、套别名）不会被规则匹配' "$J" && bad "权限规则仍留着与新规则相抵的旧句（换一种写法的 git push 不会被规则匹配）" || ok "权限规则不再留与新规则相抵的旧句"
has "$J" '编辑项目 `.claude/`（`Edit(./.claude/**)`' "权限规则 列出编辑 .claude 的拒绝条"
has "$J" '不要改成匹配任意位置的 `**/.claude/**`' "权限规则 写明不要用匹配任意位置的写法"
has "$J" '会把它也拦掉（S3 里工人 110 次写入有 12 次在那里）' "权限规则 写明理由与读数"
has "$J" '这一条对项目里所有 Claude Code 会话生效，库主自己的也算' "权限规则 写明对库主自己的会话也生效"
has "$J" '命中显式先问规则的调用在每种模式下都不自动批准' "权限规则 写明先问规则在每种模式下都不自动批准"
has "$J" '「完全访问」档下不提示，合并靠收尾工人的报告与事后对账留痕' "权限规则 git merge 按档位分述"
has "$J" '**放行**不起作用（Claude Code 官方文档：Allow rules have no effect in bypassPermissions）' "边界一节 完全访问档下放行不起作用"
# 2026-12-25 最小补法批（决策卡 36(a)）：定档检查实测先问规则由 Orca 自动放行、不弹库主——条文按实测更正
has "$J" '**拒绝**照常拦（2026-12-25 实测：编辑目标项目、编辑调度自己的 `.claude/` 都被拒）' "边界一节 拒绝照常拦（带实测）"
has "$J" '**先问**规则照常命中，但 **Orca 在这个档位下自动放行、不弹库主**' "边界一节 先问规则由 Orca 自动放行、不弹库主"
has "$J" '机械闸只有拒绝清单；调度的 git 写动作里，只有拒绝清单点到名的会被拦（推送、裸写法的 `reset --hard`／`rebase`／`filter-branch`）' "边界一节 写明该档下哪些 git 写动作会被拦"
has "$J" '库主 2026-12-25 裁定只补推送、其余不补（决策卡.md 已决事项 36）' "边界一节 带决策卡 36 的裁定"
has "$J" '其余不补（决策卡.md 已决事项 36）。这条规则是全串通配，`git …` 命令里出现「 push」字样就命中——`git stash push`、提交说明里带 push 字样的命令都会被拒；方向是多拒不少拒。' "边界一节 写明推送规则的副作用与误伤面（两批审查 Minor）"
has "$J" '换一种写法（如套 git 别名）就可能不被规则匹配——带全局选项的推送写法（`git -C . push` 等）在项目设置件与调度设置件里都由 `Bash(git * push*)` 盖住（2026-12-25 加，两边对称）' "已知限制 推送绕法的说法与新规则一致（审查 Important 2；项目件补齐后改为两边对称）"
grep -qF '项目设置件里的 `git push` 只拦裸写法' "$J" && bad "已知限制仍写着项目设置件只拦裸写法（与本批新规则相抵）" || ok "已知限制不再写项目设置件只拦裸写法"
grep -qF '换一种写法的 `git push` 不会被规则匹配' "$J" && bad "已知限制仍留着与新规则相抵的旧句（换一种写法的 git push 不会被规则匹配）" || ok "已知限制不再留与新规则相抵的旧句"
grep -qF "**先问**照常提示库主" "$J" && bad "接入步骤仍写先问照常提示库主（与实测不符）" || ok "接入步骤不再写先问照常提示库主"
has "$J" '这是 Claude Code 一层的行为：**Orca 在「完全访问」档下会自动放行先问请求，不给库主看**' "权限规则节 写明 Orca 自动放行先问请求"
has "$J" '- 切回「接受编辑」时才相关：`git config`、`git worktree`、`git branch` 在先问清单里' "边界一节 git branch 那条标明只在接受编辑档相关"
has "$J" '切回「接受编辑」时才相关' "边界一节 中间通配符的说明标明只在接受编辑档相关"
has "$J" '规则与档位一样只对新开的聊天生效' "边界一节 规则只对新开的聊天生效"
has "$J" '用两条规则——`Bash(git branch*)` 管 `git branch …`，`Bash(git * branch*)` 管 `git -C <路径> branch …`' "边界一节 git branch 两条规则各管一类写法"
has "$J" '一条不够：中间带 `*` 的规则要求 `git` 与 `branch` 之间有字符，`git branch -D x` 命不中' "边界一节 写明一条不够的原因"
has "$J" '### 定档检查（改档后的第一个调度聊天先做，约十分钟）' "定档检查一节在位"
has "$J" '读目标项目里的一个文件——应不弹库主' "定档检查第 1 项"
has "$J" '应被拒绝规则直接拒、调度停下报告、不换写法绕过' "定档检查第 4 项 新建探针应被拒、不换写法"
has "$J" '调度家目录的 `.claude/` 下一个（`Edit(./.claude/**)`）' "定档检查第 4 项 含调度自己的 .claude 探针"
has "$J" 'Orca 工作树里一个（`Edit(~/orca/workspaces/**)`' "定档检查第 4 项 含 Orca 工作树探针"
has "$J" '前两项在这个档位下本来就不弹，留着是当对照' "定档检查 前两项点明是对照"
has "$J" '调度手里没有这一节——只说「做定档检查」它会理解成自检第 4 项、只核档位（2026-12-25 实测）' "定档检查 写明调度手里没有这一节"
has "$J" '**这两条不会弹库主**（2026-12-25 实测：Orca 在「完全访问」档下自动放行先问请求）' "定档检查第 3 项 写明不弹库主"
has "$J" '两条都应是 `source=user_temporary`、`grantScope=once`、`ruleSource=projectSettings`' "定档检查第 3 项 给出记录里的判定形式"
has "$J" '第 3 项的判定对不上（见上）' "定档检查 写明第 3 项失败的处置"
has "$J" '不影响取证，看的只是判定字段' "定档检查第 3 项 写明命令报错不影响取证（审查 Minor 4）"
has "$J" '第 4 项有一处没被拒' "定档检查 写明第 4 项失败的处置"
has "$J" '是 `.claude`、工作树或约定件那几行，就回 任务卡/2026-12-25-调度档位改完全访问.md（前两条）或 任务卡/2026-12-26-目录模式JSON-第一场回看.md（约定件那条）记一笔' "定档检查 通用规则三处的失败处置指向任务卡"
has "$J" '「完全访问」档下的实效读数（2026-12-25 定档检查）：拒绝规则实测生效两条' "已知限制 实效读数：拒绝两条实测生效"
has "$J" '**先问规则命中后由 Orca 自动放行、不弹库主**——在这个宿主下它不是一道闸' "已知限制 先问不是闸"
has "$J" '现在应是「完全访问」' "调度自检一节 现应是完全访问"
has "$J" '「完全访问」档下拒绝规则拦不住的地方（2026-12-25 盘点四处，2026-12-26 补掉半处）' "已知限制 写明完全访问档下拒绝规则拦不住的地方（盘点四处、补掉半处）"
has "$J" '工人用编辑工具写工作树之外的地方（主检出、别的仓库）不提示也没有规则拦' "已知限制 第四处＝工人越工作树的编辑工具写入"
has "$J" '按项目加的那行拒绝规则只装在调度家目录，工人的设置件与库主自己的会话共用' "已知限制 写明为什么不为工人加绝对路径拒绝"
has "$J" '退路二：想恢复有人逐条过目 → 在 Orca 把调度钉回「接受编辑」' "退路二 改为钉回接受编辑"
has "$J" '钉回去之前先把那一项与上面第 4 步改回「接受编辑」并重装' "退路二 写明钉回之前先改条文"
nd=$(sed -n '/^### 定档检查/,/^## 调度自检/p' "$J" | grep -cE '^[1-4]\. ')
[ "$nd" -eq 4 ] && ok "定档检查恰四项" || bad "定档检查带编号的项 $nd 条，应为 4"

# ---- README ----
has "$R" '该档下**放行不起作用**' "装法表 完全访问档下放行不起作用"
has "$R" '该档下**放行不起作用**，**先问**规则照常命中但 Orca 自动放行、不弹库主（两张都留着给切回「接受编辑」时用），起作用的只有**拒绝**（2026-12-25 实测）' "装法表 起作用的只有拒绝、先问由 Orca 自动放行"
grep -qF "**先问与拒绝照常生效**" "$R" && bad "装法表仍写先问与拒绝照常生效（与实测不符）" || ok "装法表不再写先问与拒绝照常生效"
has "$R" '`git branch` 整个子命令与配置执行入口' "装法表 先问含 git branch 整个子命令"
has "$R" '**拒绝**：推送（含 `git -C <路径> push` 等写法）与装卸依赖；编辑 Orca 工作树；编辑调度自己的 `.claude/`' "装法表 拒绝三项（推送含 -C 写法）"
has "$R" '**另按项目加两行**（读目标项目一行进放行、不许编辑目标项目一行进拒绝）' "装法表 按项目加两行"
has "$R" '拒绝里含「不许编辑项目 `.claude/`」一条，与盖住带全局选项推送写法的 `Bash(git * push*)` 一条，2026-12-25 加' "装法表 项目设置件的拒绝里含 .claude 一条与推送一条"
has "$R" '项目专属读规则与拒绝规则（各一行）' "重装一节 两种项目行都是并入不覆盖"
has "$R" '装完核一眼这三行还在' "重装一节 核一眼三行"

# ---- 计划任务书第 4 步：射程句与库模板同句 ----
if [ "$LIB" != "-" ] && [ -f "$LIB/templates/计划模板.md" ]; then
  same=$(python -X utf8 -I - "$B" "$LIB/templates/计划模板.md" <<'PY'
import io, sys
KEY = "新测试、新代码的期望值属起草预期"
a, b = io.open(sys.argv[1], encoding="utf-8").read(), io.open(sys.argv[2], encoding="utf-8").read()


def sentence(t):
    for seg in t.replace("；", "。").split("。"):
        if KEY in seg:
            return seg.strip()
    return ""


sa, sb = sentence(a), sentence(b)
print("PASS" if sa and sa == sb else "FAIL")
PY
)
  [ "$same" = "PASS" ] && ok "计划任务书第 4 步的射程句与库 templates/计划模板.md 同句" || bad "计划任务书第 4 步的射程句与库模板不同句或取不到"
else
  has "$B" '新测试、新代码的期望值属起草预期（按设计稿与用例数推算），不为取值先写参照实现或预跑新测试' "计划任务书第 4 步含起草核对射程句（未与库模板比对）"
fi
has "$B" '核既有行为的环境探针（换区域设置或编码跑一遍看输出）照做，它核的是既有代码的事实' "计划任务书第 4 步 环境探针照做"
has "$B" '不写参考实现、不做变异测试——测试的判别力归计划审查管' "计划任务书第 4 步 减法②的句子还在"
nb=$(grep -cE '^[0-9]+\. ' "$B")
[ "$nb" -eq 6 ] && ok "计划任务书步骤仍六步（没加步）" || bad "计划任务书步骤 $nb 步，应为 6"

# ---- 设计稿追记与参数卡 ----
has "$D" '〔2026-12-25 重开并改定：调度钉「完全访问」。' "设计稿 取舍 4 追记重开并改定"
has "$D" '库主 2026-12-25 批准（决策卡.md 已决事项 35），细目见 任务卡/2026-12-25-调度档位改完全访问.md〕' "设计稿 取舍 4 追记指向决策卡与任务卡"
nd2=$(grep -cF '〔2026-12-25 改钉「完全访问」，见取舍 4 的追记〕' "$D")
[ "$nd2" -eq 2 ] && ok "设计稿 两处「钉接受编辑」原文各带一条改钉追记（$nd2）" || bad "设计稿改钉追记应两处，实得 $nd2"
has "$D" 'auto 模式要求 Claude Opus 4.6 及以上、Sonnet 4.6 及以上、Haiku 5.5 或 Fable 模型' "设计稿 替我批准的追记按文档原句写模型清单"
has "$D" '调度写目标项目与调度自己的 `.claude/` 改用拒绝规则补回；`.git` 没有对应规则' "设计稿 取舍 4 追记的补回范围写准（审查 Minor 1）"
grep -qF "失去的两处闸（调度写目标项目、受保护路径）改用拒绝规则补回" "$D" && bad "设计稿取舍 4 追记仍说两处闸都已补回" || ok "设计稿取舍 4 追记不再说两处闸都已补回"
has AGENTS.md '默认「完全访问」——2026-12-25 库主裁定由「接受编辑」改定，决策卡.md 已决事项 35' "参数卡 默认档位改为完全访问"
has AGENTS.md '**2026-12-25 改钉「完全访问」**' "参数卡 改钉追记在位"
has AGENTS.md '该档下放行规则不起作用（整张留作切回「接受编辑」时的配置）' "参数卡 写明放行不起作用"
has AGENTS.md '先问规则命中后由 Orca 自动放行、不弹库主（会话日志无审批条目）——该宿主下起作用的机械闸只有拒绝规则' "参数卡 写明先问由 Orca 自动放行、机械闸只有拒绝规则"
has AGENTS.md '库主裁定先问清单留着、只补一条推送的拒绝规则（决策卡.md 已决事项 36）' "参数卡 带决策卡 36 的裁定"
has AGENTS.md '并加一条盖住带全局选项推送写法的 `Bash(git * push*)`（库主 2026-12-25 同意、与调度件对称，决策卡.md 已决事项 39）' "参数卡 写明项目设置件的推送规则（决策卡 39）"
has AGENTS.md '工人用编辑工具写工作树之外的地方不提示也没有规则拦' "参数卡 失去的闸含工人越工作树的编辑工具写入（审查 Important 2）"
has AGENTS.md '、先问规则不弹库主（Orca 自动放行）' "参数卡 失去的闸含先问不弹库主"
has AGENTS.md '只对新开的调度聊天生效（任务卡/2026-12-25-调度档位改完全访问.md）' "参数卡 写明只对新开聊天生效并指向任务卡"
has "$D" '2026-12-25 定档检查实测补正：先问规则在 Claude Code 层命中，但 Orca 在这个档位下自动放行、不弹库主，机械闸只有拒绝规则' "设计稿 取舍 4 追记带实测补正"
T="任务卡/2026-12-25-调度档位改完全访问.md"
has "$T" '四条作废或不做；`git branch` 进先问清单——决策卡 35(d) 写的是删除与改名四种写法，落地为整个子命令两条规则' "任务卡 四条残余与 git branch 分两拨写（审查 Minor 6）"
has 任务卡/2026-12-24-S3回看.md 'Claude Opus 4.6 or later, Sonnet 4.6 or later, Haiku 5.5, or a Fable model' "S3 回看卡 auto 模式模型清单按文档原句更正"

# ---- 2026-12-26 第一场回看追加批（库主「这部分1-8按你建议执行即可」，决策卡.md 已决事项 43）：两条新拒绝规则与它们的文档钉（调度约定那几条已退役）----
K="任务卡/2026-12-26-目录模式JSON-第一场回看.md"
has "$S" '"Edit(./SOUL.md)"' "调度规则 拒绝清单含不许编辑 SOUL.md"
has "$S" '"Edit(./skills/agent-team-dispatch/**)"' "调度规则 拒绝清单含不许编辑 skills/agent-team-dispatch"
has "$J" '2026-12-26 起拒绝清单另加两条不许编辑调度自己的约定件（`Edit(./SOUL.md)`、`Edit(./skills/agent-team-dispatch/**)`；库主批第一场回看建议，决策卡.md 已决事项 43）' "接入步骤 边界节写明两条新拒绝规则与出处"
has "$J" '调度家目录的 `skills/agent-team-dispatch/` 下一个（`Edit(./skills/agent-team-dispatch/**)`；2026-12-26 加，2026-12-27 首测生效）' "定档检查第 4 项 含约定件探针（第四处）"
has "$J" '——共四处，各对应一条拒绝规则' "定档检查第 4 项 写明共四处"
! grep -qF -- '改自己的技能文件不被拦；' "$J" && ok "接入步骤 已不把「真路径改自己的技能文件」列为拦不住" || bad "接入步骤 仍把「真路径改自己的技能文件」列为拦不住"
has AGENTS.md '不许编辑调度自己的约定件（`Edit(./SOUL.md)`、`Edit(./skills/agent-team-dispatch/**)`，调度件拒绝 21；库主批第一场回看建议 1，决策卡.md 已决事项 43）' "参数卡 写明两条新拒绝规则与出处"
has 决策卡.md '43. 第一场回看「二、偏离与新发现」1–8 按建议执行（2026-12-26）' "决策卡 已决事项 43 在位"
has "$K" '追加批执行记录（2026-12-26）' "回看卡 追加批执行记录在位"
# ---- 2026-12-26 追加批·独立审查处置：装法表摘要、SOUL.md 那条不单独设探针、推送条读数 ----
has "$R" '编辑调度自己的约定件（`SOUL.md`、`skills/agent-team-dispatch/`，2026-12-26 加）' "装法表 调度设置件的拒绝摘要含不许编辑约定件"
has "$J" '`SOUL.md` 那条（`Edit(./SOUL.md)`）不单独设探针' "定档检查第 4 项 写明 SOUL.md 那条不单独设探针"
has "$J" '推送那条 `Bash(git * push*)` 2026-12-26 第一场补测生效' "已知限制 实效读数补齐推送条"
has "$J" '（`SOUL.md` 那条不单独设探针——测它得动已有文件，与 skills 那条同型写法，靠第四处推定）' "接入步骤 边界节写明 SOUL.md 那条靠第四处推定"
# ---- 2026-12-29 场一回看批（库主「都按你建议修改」，决策卡.md 已决事项 53）：两侧各补一条 Bash(uv lock*)、约定件规则首测读数回填；铁律 3 那句由 sp-layering-verify.sh 的哈希钉 ----
K2="任务卡/2026-12-27-sort按合计排序-场一回看.md"
has "$S" '"Bash(uv lock*)"' "调度规则 拒绝清单含 uv lock*"
has "$P" '"Bash(uv lock*)"' "项目规则 拒绝清单含 uv lock*"
has "$J" '`uv lock` 2026-12-29 加——场一里工人跑 `uv lock --upgrade-package pytest && uv sync` 没人拦，库主同意两侧各补这一条（决策卡.md 已决事项 53）' "权限规则 写明 uv lock 那条的来由与出处"
has "$J" '残余登记不修：工人先改 `pyproject.toml` 再 `uv sync` 或 `uv run`〔两条都在放行清单里，为起环境备的；`uv run` 会隐式同步环境〕仍会顺带重锁' "权限规则 写明残余（uv sync 与 uv run 的隐式同步）与登记不修"
has "$J" '库主明确解除禁止清单里的某一条、要真办时，对应的拒绝规则不会跟着认——这一条也得像 `.claude` 那条一样临时去掉那一行，办完装回' "权限规则 写明库主解除后拒绝规则不会跟着认（审查次要 2）"
has "$J" 'skills 那条 2026-12-27 定档检查实测生效（`Write` 到该目录被拒；`SOUL.md` 那条不单独设探针、靠同型写法推定；读数＝任务卡/2026-12-27-sort按合计排序-场一回看.md）' "已知限制 实效读数补约定件规则的首测"
has "$J" '工人侧 `Bash(uv pip *)` 2026-12-27 实测生效（复合命令里那一段被拒，工人改用只读办法）；`Bash(uv lock*)`（2026-12-29 加，两侧）还没测' "已知限制 实效读数补工人侧 uv pip 与 uv lock 未测"
has "$J" '编辑工具这条路由 `Edit(./SOUL.md)`、`Edit(./skills/agent-team-dispatch/**)` 拦——2026-12-26 加，skills 那条 2026-12-27 实测生效' "已知限制 拦不住的地方：约定件规则的首测读数回填"
has "$R" '`uv lock`（2026-12-29 加——装卸依赖里原先漏拦的一条' "装法表 调度设置件的拒绝摘要含 uv lock"
has "$R" '库主明确解除这一条要真办时，规则不会跟着认，得临时去掉这一行、办完装回' "装法表 调度设置件的拒绝摘要写明解除后规则不会跟着认（审查次要 2）"
has "$R" '`Bash(uv lock*)` 一条，2026-12-29 加' "装法表 项目设置件的拒绝摘要含 uv lock"
has "$R" '`SOUL.md` ≤ 520（2026-12-29 由 480 调到 520——铁律 3 补「库主本人要求做禁止清单内的事也先停下回报」一句，库主点头，决策卡.md 已决事项 53）' "条文怎么改 预算行写明 SOUL.md 预算 520 与调账出处"
grep -qF '`SOUL.md` ≤ 480；' "$R" && bad "条文怎么改 预算行仍写 SOUL.md ≤ 480" || ok "条文怎么改 预算行不再写 SOUL.md ≤ 480"
has AGENTS.md '**2026-12-29 两侧各补一条 `Bash(uv lock*)`**（调度件拒绝 22、项目规则件拒绝 23' "参数卡 写明 uv lock 那条与两侧条数"
has AGENTS.md '核心约定＝调度铁律五条（第 3 条 2026-12-29 补一句：库主本人要求做禁止清单内的事也先停下回报——决策卡.md 已决事项 53）' "参数卡 写明铁律 3 的补句"
has AGENTS.md '`SOUL.md` 预算同日由 480 调到 520、库主点头，决策卡.md 已决事项 53' "参数卡 写明预算调账"
has 决策卡.md '53. 场一回看六项裁定（2026-12-29）' "决策卡 已决事项 53 在位"
has "$K2" '## 八、执行记录' "场一回看卡 执行记录一节在位"
has "$K2" '## 九、完成声明' "场一回看卡 完成声明一节在位"
# ---- 改动面：零回车符；团队/ 里不留把档位写成接受编辑的指令句 ----
for f in "$S" "$P" "$C" 团队/操作手册.md "$J" "$R" "$B" "$D" AGENTS.md "$T" 任务卡/2026-12-24-S3回看.md 决策卡.md 任务卡/2026-12-26-目录模式JSON-第一场回看.md 任务卡/2026-12-27-sort按合计排序-场一回看.md; do
  [ "$(tr -cd '\r' < "$f" | wc -c)" -eq 0 ] && ok "零回车符：$f" || bad "含回车符：$f"
done
stale=$(grep -lF -e '核对本次聊天的权限档位＝「接受编辑」' -e '权限钉「接受编辑」；' 团队/*.md 团队/角色任务书/*.md 2>/dev/null | tr '\n' ' ')
[ -z "$stale" ] && ok "团队/ 里没有把档位写成「接受编辑」的指令句" || bad "团队/ 里仍留有写「接受编辑」的指令句：$stale"

echo "SUMMARY pass=$pass fail=$fail"
[ "$fail" -eq 0 ]
