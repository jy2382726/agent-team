# 调度 bot 家目录待装文件的打包与核对（入库件，2026-12-27 起在 tools/）。装法的唯一出处＝团队/README.md 装法表。
# 用法：
#   python -I sp-bot-pack.py stage <agent-team 仓库根> <打包目录>        从 团队/ 源头生成待装文件并自检
#   python -I sp-bot-pack.py verify <agent-team 仓库根> <bot 家目录>     装后机检：bot 家目录里的文件与源头逐对比对
#   python -I sp-bot-pack.py install <打包目录> <bot 家目录> [项目专属拒绝规则]   把打包目录装进 bot 家目录（只写装法表列出的位置；装前已填的项目名、项目专属读规则与拒绝规则带过去；
#                                                                   给了项目专属拒绝规则而装前文件里没有，就按接入步骤第 5 步加上——2026-12-25 档位批。
#                                                                   装前文件里有本脚本不认识的规则时拒绝装机、退出码 2（整件覆盖会把它们静默丢掉，装后 verify 查不出来）
#   2026-12-26 条文分层：加操作手册三件（团队/操作手册.md 按二级节切）与约定层字数预算，退六条内容钉——约定与手册只核「装进去的与源头一致」
import hashlib
import io
import json
import os
import re
import shutil
import sys

ROOT = None
IDENT = "## 身份与铁律（装进 SOUL.md）"
RULES = "## 运行规则（装进 skills/agent-team-dispatch/SKILL.md）"
REFS = ["工人通用条款.md", "禁止清单.md", "派活说明格式.md"]
# 两节范式增补各成一个参考件（2026-12-24 流程减法③）：调度按项目范式只读对应那一份
ADDED = [("范式增补-BMAD.md", "## BMAD 项目增补（装进 skills/agent-team-dispatch/references/范式增补-BMAD.md）"),
         ("范式增补-SP.md", "## SP 项目增补（装进 skills/agent-team-dispatch/references/范式增补-SP.md）")]
# 操作手册一个源头、三个二级节，各成一个参考件（2026-12-26 条文分层）：做法、实测结论与来龙去脉，不是约束
MANUAL_SRC = "操作手册.md"
MANUAL_FILES = ["操作手册-通用.md", "操作手册-BMAD.md", "操作手册-SP.md"]
# 约定层字数预算（字符数含换行；量的是源头切出的正文，SOUL.md 取 <项目名> 占位符形态）。调预算须库主点头并记决策卡
#   SOUL.md：480（2026-12-26 条文分层定）→ 520（2026-12-29 场一回看批：铁律 3 补「库主本人要求做禁止清单内的事也先停下回报」一句，
#   正文 473 → 511；库主点头，决策卡.md 已决事项 53）
BUDGET = {"soul": 520, "rules": 3000, "范式增补-BMAD.md": 1850, "范式增补-SP.md": 2700}
BUDGET_NAME = {"soul": "SOUL.md", "rules": "SKILL.md 正文", "范式增补-BMAD.md": "范式增补-BMAD.md", "范式增补-SP.md": "范式增补-SP.md"}


def parts():
    """把 调度约定.md 按二级节切开：soul＝「身份与铁律」正文；rules＝「运行规则」正文（到下一个二级节为止）；其余键＝范式增补文件名。"""
    lines = conv_text("调度约定.md").split("\n")
    a, b = lines.index(IDENT), lines.index(RULES)
    secs = [i for i, l in enumerate(lines) if l.startswith("## ")]
    out = {"soul": "\n".join(lines[a + 1:b]).strip("\n") + "\n"}
    for name, head in ADDED:
        i = lines.index(head)
        nxt = [j for j in secs if j > i]
        out[name] = "\n".join(lines[i + 1:(nxt[0] if nxt else len(lines))]).strip("\n") + "\n"
    first_added = min(lines.index(h) for _n, h in ADDED)
    out["rules"] = "\n".join(lines[b + 1:first_added]).strip("\n") + "\n"
    return out


def manual_parts(text):
    """把 操作手册.md 按二级节切开：键＝标题括号里 references/ 之后到「）」之前的文件名，值＝该节正文。标题里写不出文件名就报错停下（不静默丢）。"""
    ls = text.split("\n")
    secs = [i for i, l in enumerate(ls) if l.startswith("## ")]
    out = {}
    for i in secs:
        nxt = [k for k in secs if k > i]
        m = re.search(r"references/(操作手册-[^（）]+)）", ls[i])
        if not m:
            raise ValueError("操作手册.md 的二级节标题里写不出装到哪（应形如「（装进 skills/agent-team-dispatch/references/操作手册-….md）」）：%s" % ls[i])
        if m.group(1) in out:
            # 两节指向同一个文件名时，后者会静默覆盖前者、三条检查却全过（2026-12-26 独立审查次要 9）——报错停下
            raise ValueError("操作手册.md 有两个二级节装到同一个文件 %s：%s" % (m.group(1), ls[i]))
        out[m.group(1)] = "\n".join(ls[i + 1:(nxt[0] if nxt else len(ls))]).strip("\n") + "\n"
    return out


def read(p):
    return io.open(p, encoding="utf-8", newline="").read()


def sha(p):
    return hashlib.sha256(io.open(p, "rb").read()).hexdigest()


def conv_text(s):
    return read(os.path.join(ROOT, "团队", s))


def build(stage):
    p = parts()
    soul_body, rules_body = p["soul"], p["rules"]
    header = (
        "---\n"
        "name: agent-team-dispatch\n"
        "description: agent-team 调度运行规则——派活、对账、处理停点、代批权限、自检时必读\n"
        "---\n\n"
    )
    if os.path.exists(stage):
        shutil.rmtree(stage)
    skill = os.path.join(stage, "skills", "agent-team-dispatch")
    os.makedirs(os.path.join(skill, "references", "角色任务书"))
    os.makedirs(os.path.join(stage, ".claude"))
    io.open(os.path.join(stage, "SOUL.md"), "w", encoding="utf-8", newline="").write(soul_body)
    io.open(os.path.join(skill, "SKILL.md"), "w", encoding="utf-8", newline="").write(header + rules_body)
    for name, _head in ADDED:
        io.open(os.path.join(skill, "references", name), "w", encoding="utf-8", newline="").write(p[name])
    for name, body in manual_parts(conv_text(MANUAL_SRC)).items():
        io.open(os.path.join(skill, "references", name), "w", encoding="utf-8", newline="").write(body)
    for f in REFS:
        io.open(os.path.join(skill, "references", f), "w", encoding="utf-8", newline="").write(conv_text(f))
    books = sorted(f for f in os.listdir(os.path.join(ROOT, "团队", "角色任务书")) if f.endswith(".md"))
    for f in books:
        io.open(os.path.join(skill, "references", "角色任务书", f), "w", encoding="utf-8", newline="").write(
            read(os.path.join(ROOT, "团队", "角色任务书", f)))
    shutil.copyfile(os.path.join(ROOT, "团队", "接入材料", "settings.dispatch.json"),
                    os.path.join(stage, ".claude", "settings.json"))


def banned_ok(home_text, src_text):
    """禁止清单副本对源头：返回 (是否相符, 项目项条数)。相同＝相符、0 条；否则占位行之前与之后须逐行相同，中间是「- 」开头的条目。"""
    marker = "（接入时在此追加项目项。）"
    if home_text == src_text:
        return True, 0
    s, h = src_text.split("\n"), home_text.split("\n")
    if marker not in s:
        return False, -1
    i = s.index(marker)
    tail = s[i + 1:]
    n = len(tail)
    tail_h = h[len(h) - n:] if n else []
    items = h[i:len(h) - n] if n else h[i:]
    return (h[:i] == s[:i] and tail_h == tail and len(items) > 0 and all(l.startswith("- ") for l in items)), len(items)


def check(stage, installed=False):
    """返回 (通过数, 失败列表)；比对对象＝团队/ 源头与结构要求。installed=True 表示 stage 是装后的 bot 家目录"""
    ok, bad = 0, []

    def yes(cond, label):
        nonlocal ok
        if cond:
            ok += 1
            print("PASS  " + label)
        else:
            bad.append(label)

    skill = os.path.join(stage, "skills", "agent-team-dispatch")
    src = conv_text("调度约定.md").split("\n")
    a, b = src.index(IDENT), src.index(RULES)
    soul = read(os.path.join(stage, "SOUL.md"))
    # 首行的项目名占位允许被填实（库主让调度自己填，2026-12-21）；比对前归一成占位形
    soul_n = re.sub(r"「[^「」<>]+-调度」", "「<项目名>-调度」", soul, count=1)
    skill_md = read(os.path.join(skill, "SKILL.md"))
    yes(soul_n == "\n".join(src[a + 1:b]).strip("\n") + "\n", "SOUL.md＝「身份与铁律」节正文（整文件替换；首行项目名占位可填实）")
    hl = [l for l in soul.split("\n") if l[:3] in ("1. ", "2. ", "3. ", "4. ", "5. ")]
    yes(len(hl) == 5, "SOUL.md 铁律五条（读到 %d 条带编号的行）" % len(hl))
    want_head = ("---\nname: agent-team-dispatch\n"
                 "description: agent-team 调度运行规则——派活、对账、处理停点、代批权限、自检时必读\n---\n\n")
    p = parts()
    yes(skill_md == want_head + p["rules"], "SKILL.md＝文件头四行＋「运行规则」节正文（核心约定、自检、家目录三节）")
    for h in ("### 核心约定（第 1–14 条）", "### 自检（库主说「自检」时）", "### 家目录里谁放什么"):
        yes(h in skill_md, "SKILL.md 含「%s」" % h[4:])
    leaked = [l for l in skill_md.split(chr(10)) if re.match("^(1[5-9]|2[0-9]|3[0-3])[.] ", l)]
    yes(not leaked, "SKILL.md 不含第 15–33 条（两节范式增补已拆出，调度按范式按需读）")
    for name, _head in ADDED:
        fp = os.path.join(skill, "references", name)
        yes(os.path.isfile(fp) and read(fp) == p[name], "references/%s＝对应范式增补节正文" % name)
    got_added = sorted(f for f in os.listdir(os.path.join(skill, "references")) if f.startswith("范式增补-"))
    yes(got_added == sorted(n for n, _h in ADDED), "references/ 下范式增补恰两份")
    # 操作手册三件（2026-12-26 条文分层）：三个固定名逐个与源头那一节比；references/ 下以「操作手册-」起头的文件名须恰为这三个——缺或多都报红，不静默补、不静默丢
    mp = manual_parts(conv_text(MANUAL_SRC))
    for name in MANUAL_FILES:
        fp = os.path.join(skill, "references", name)
        yes(os.path.isfile(fp) and read(fp) == mp.get(name), "references/%s＝对应手册节正文" % name)
    got_manual = sorted(f for f in os.listdir(os.path.join(skill, "references")) if f.startswith("操作手册-"))
    yes(got_manual == sorted(MANUAL_FILES), "references/ 下操作手册恰三份（实得 %d 份：%s）" % (len(got_manual), got_manual))
    # 约定层字数预算：量源头切出的正文（SOUL.md 取占位符形态，装后项目名填实不计）；超了报红，装机自检过不去
    sizes = [(k, len(p[k])) for k in ("soul", "rules", "范式增补-BMAD.md", "范式增补-SP.md")]
    over = ["%s %d/%d" % (BUDGET_NAME[k], n, BUDGET[k]) for k, n in sizes if n > BUDGET[k]]
    yes(not over, "约定层不超预算（%s）%s" % ("，".join("%s %d/%d" % (BUDGET_NAME[k], n, BUDGET[k]) for k, n in sizes),
                                          "" if not over else "；超预算：" + "、".join(over)))
    for f in REFS:
        p = os.path.join(skill, "references", f)
        if f == "禁止清单.md":
            # 源头写明「接入时由调度从参数卡摘出项目项」：固定项须相同，占位行可换成若干条「- 」开头的条目
            fixed_ok, n_items = banned_ok(read(p), conv_text(f)) if os.path.isfile(p) else (False, -1)
            yes(fixed_ok, "references/禁止清单.md 固定项与源头相同、项目项按源头说明填实（%d 条）" % max(n_items, 0))
        else:
            yes(os.path.isfile(p) and sha(p) == sha(os.path.join(ROOT, "团队", f)), "references/%s 与源头逐字节相同" % f)
    books = sorted(f for f in os.listdir(os.path.join(ROOT, "团队", "角色任务书")) if f.endswith(".md"))
    for f in books:
        p = os.path.join(skill, "references", "角色任务书", f)
        yes(os.path.isfile(p) and sha(p) == sha(os.path.join(ROOT, "团队", "角色任务书", f)), "references/角色任务书/%s 与源头逐字节相同" % f)
    got = sorted(os.listdir(os.path.join(skill, "references", "角色任务书")))
    yes(got == books, "references/角色任务书 恰为源头九件（多出或缺漏皆不符）")
    sp = os.path.join(stage, ".claude", "settings.json")
    src_sp = os.path.join(ROOT, "团队", "接入材料", "settings.dispatch.json")
    yes(os.path.isfile(sp), ".claude/settings.json 在位")
    same_bytes = os.path.isfile(sp) and sha(sp) == sha(src_sp)
    if not installed:
        yes(same_bytes, ".claude/settings.json 与 settings.dispatch.json 逐字节相同")
    try:
        d = json.loads(read(sp))
        yes(list(d.keys()) == ["permissions"] and set(d["permissions"].keys()) <= {"allow", "ask", "deny"},
            "调度免提示规则 JSON 合法、顶层只有 permissions")
        yes("Bash(orca orchestration worker-release *)" in d["permissions"]["allow"],
            "调度免提示规则放行 worker-release（库主裁定「收尾走甲」带出：调度收尾时释放收尾工人）")
        yes(not any("git merge" in r or "git push" in r for r in d["permissions"]["allow"]), "调度免提示规则不放行合并与推送")
        ask_rules = d["permissions"].get("ask") or []
        yes({"Bash(git * -c *)", "Bash(git * commit*)", "Bash(git * --output*)"} <= set(ask_rules) and all(r.startswith("Bash(git ") for r in ask_rules),
            "调度免提示规则把 git 的写动作、-c、--output 列为每次先问，且先问清单只有 git 规则（共 %d 条）" % len(ask_rules))
        # 2026-12-25 档位批：「完全访问」档下放行不起作用，先问与拒绝是仅剩的命令级闸——三条新规则逐条在位，.claude 那条不许写成匹配任意位置
        deny_rules = d["permissions"].get("deny") or []
        yes({"Bash(git branch*)", "Bash(git * branch*)"} <= set(ask_rules),
            "调度免提示规则把 git branch 整个子命令列为先问，且是两条规则（不带与带全局选项的写法各一条）")
        yes({"Edit(~/orca/workspaces/**)", "Edit(./.claude/**)", "Edit(./SOUL.md)", "Edit(./skills/agent-team-dispatch/**)"} <= set(deny_rules), "调度免提示规则的拒绝清单含不许编辑 Orca 工作树、自己的 .claude/ 与自己的约定件")
        yes(not [r for r in deny_rules if "**/.claude" in r], "拒绝清单没有匹配任意位置的 .claude 规则（那会拦工人写自动记忆）")
        yes("Bash(git * push*)" in deny_rules, "调度免提示规则的拒绝清单含 git * push*（git -C <路径> push 等写法，2026-12-25 决策卡 36）")
        yes("Bash(uv lock*)" in deny_rules, "调度免提示规则的拒绝清单含 uv lock*（装卸依赖里原先漏拦的一条，2026-12-29 决策卡 53）")
        yes("Bash(git branch *)" in d["permissions"].get("allow", []), "放行清单仍留着 git branch *（切回「接受编辑」时用；先问先于放行，平时不起作用）")
        yes("additionalDirectories" not in read(sp), "调度免提示规则不含 additionalDirectories（那会让调度改项目文件也自动放行）")
        # verify 模式下 stage 是 bot 家目录：装后允许比源头多出项目专属的读规则与拒绝规则（接入步骤第 5 步，每接一个项目各一行），其余必须相同
        try:
            sd = json.loads(read(src_sp))
        except ValueError:
            sd = None
        if sd is None:
            yes(False, "源头 settings.dispatch.json 不是合法 JSON，无法比对规则集合")
        else:
            a_inst, a_src = d["permissions"].get("allow", []), sd["permissions"].get("allow", [])
            n_inst, n_src = d["permissions"].get("deny", []), sd["permissions"].get("deny", [])
            extra = [r for r in a_inst if r not in a_src]
            missing = [r for r in a_src if r not in a_inst]
            extra_d = [r for r in n_inst if r not in n_src]
            missing_d = [r for r in n_src if r not in n_inst]
            yes(not missing, "装后的放行规则包含源头全部规则（缺 %d 条）" % len(missing))
            yes(not missing_d, "装后的拒绝规则包含源头全部规则（缺 %d 条）" % len(missing_d))
            if installed:
                # 装后文件去掉项目专属的读规则与拒绝规则，须与源头相同（连排版与键序都比；缺规则也会在这里露出来）
                d_wo = dict(d)
                d_wo["permissions"] = dict(d["permissions"], allow=[r for r in a_inst if r not in extra],
                                           deny=[r for r in n_inst if r not in extra_d])
                yes(json.dumps(d_wo, indent=2, ensure_ascii=False) + "\n" == read(src_sp),
                    ".claude/settings.json 去掉项目专属的读规则与拒绝规则后与 settings.dispatch.json 相同（含排版与键序）")
            yes(all(PROJECT_READ.match(r) for r in extra),
                "装后多出的放行规则只有项目专属的读规则（多出 %d 条：%s）" % (len(extra), extra))
            yes(all(PROJECT_EDIT.match(r) for r in extra_d),
                "装后多出的拒绝规则只有项目专属的不许编辑规则（多出 %d 条：%s）" % (len(extra_d), extra_d))
            yes(d["permissions"].get("ask") == sd["permissions"].get("ask"), "装后的先问清单与源头逐条相同")
            yes(len(a_inst) == len(set(a_inst)) and len(n_inst) == len(set(n_inst)),
                "装后的放行与拒绝清单内无重复条目（2026-12-25 独立审查 Minor 3：成员判断看不出重复）")
    except Exception as e:  # noqa: BLE001
        yes(False, "调度免提示规则 JSON 合法（%s）" % e)
    # 只查装法表列出的范围：verify 模式下 stage 是 bot 家目录，Orca 与 bot 自己写的文件（bot.json、MEMORY.md 等）不在比对之列
    scoped = [os.path.join(stage, "SOUL.md"), sp]
    for root, _dirs, files in os.walk(os.path.join(stage, "skills")):
        scoped += [os.path.join(root, f) for f in files]
    for p in scoped:
        if os.path.isfile(p):
            yes(b"\r" not in io.open(p, "rb").read(), "零回车符：%s" % os.path.relpath(p, stage).replace(os.sep, "/"))
    return ok, bad


# 项目专属行的三种写法：// 绝对、~/ 家目录、盘符形式（接入步骤「定档检查」的备选写法）——都要能带着走，否则重装会把它冲掉而 verify 查不出来（2026-12-25 独立审查 Important 1）
PROJECT_PATH = r"((?://|~/)[^ ]+|[A-Za-z]:/[^ ]+)/\*\*"
PROJECT_READ = re.compile(r"^Read\(" + PROJECT_PATH + r"\)$")
PROJECT_EDIT = re.compile(r"^Edit\(" + PROJECT_PATH + r"\)$")
FILLED_NAME = re.compile(r"「([^「」<>]+)-调度」")


def uniq(xs):
    out = []
    for x in xs:
        if x not in out:
            out.append(x)
    return out


def install(stage, home, project_deny=None):
    """只写装法表列出的位置：SOUL.md（整文件替换，装前已填实的项目名带到新文件）、
    .claude/settings.json（装前已加的项目专属读规则与拒绝规则带到新文件；给了 project_deny 而装前没有，就加上）、skills/agent-team-dispatch/**
    装前文件里有本脚本不认识的规则（既不在源头、也不是项目专属行）时拒绝装机并退出码 2——整件覆盖会把它们静默丢掉。"""
    if not os.path.isdir(home):
        print("bot 家目录不存在：%s" % home)
        return 2
    dst_skill = os.path.join(home, "skills", "agent-team-dispatch")
    # SOUL.md：首行的项目名占位若装前已被填实，照填实的带过去（其余整文件替换）
    soul_new = read(os.path.join(stage, "SOUL.md"))
    soul_home = os.path.join(home, "SOUL.md")
    filled = FILLED_NAME.search(read(soul_home)) if os.path.isfile(soul_home) else None
    if filled and "「<项目名>-调度」" in soul_new:
        soul_new = soul_new.replace("「<项目名>-调度」", "「%s-调度」" % filled.group(1), 1)
    # settings：整件换成新打包的；装前按接入步骤第 5 步加的项目专属读规则（allow 末尾）与拒绝规则（deny 末尾）接过去（整件覆盖会把它们冲掉）
    sp_new = read(os.path.join(stage, ".claude", "settings.json"))
    sp_home = os.path.join(home, ".claude", "settings.json")
    d_new = json.loads(sp_new)
    kept, kept_d, dropped = [], [], []
    if os.path.isfile(sp_home):
        try:
            old = json.loads(read(sp_home)).get("permissions", {})
        except ValueError as e:
            print("装前的 .claude/settings.json 不是合法 JSON，不覆盖：%s" % e)
            return 2
        old_allow, old_deny = old.get("allow", []), old.get("deny", [])
        kept = uniq(r for r in old_allow if PROJECT_READ.match(r) and r not in d_new["permissions"]["allow"])
        kept_d = uniq(r for r in old_deny if PROJECT_EDIT.match(r) and r not in d_new["permissions"]["deny"])
        src_rules = set(sum(d_new["permissions"].values(), []))
        carry = set(kept) | set(kept_d)
        dropped = [r for k in ("allow", "ask", "deny") for r in old.get(k, []) if r not in src_rules and r not in carry]
    if project_deny:
        if not PROJECT_EDIT.match(project_deny):
            print("项目专属拒绝规则的写法不对（应为 Edit(//…/**)、Edit(~/…/**) 或 Edit(<盘符>:/…/**)）：%s" % project_deny)
            return 2
        if project_deny not in kept_d and project_deny not in d_new["permissions"]["deny"]:
            kept_d.append(project_deny)
    if dropped:
        # 静默丢规则＝丢闸（拒绝规则）或丢免提示（放行规则），而装后 verify 只比「装后多出的」，看不出丢——所以在这里硬停
        print("REFUSE 装前文件里有本脚本不认识的规则，整件覆盖会把它们丢掉；先人工核对（该留的手工并进源头或按项目行处理，不该留的先从装前文件删掉）再装：%s" % dropped)
        return 2
    if kept or kept_d:
        d_new["permissions"]["allow"] += kept
        d_new["permissions"]["deny"] += kept_d
        sp_new = json.dumps(d_new, indent=2, ensure_ascii=False) + "\n"
    os.makedirs(os.path.dirname(sp_home), exist_ok=True)
    io.open(soul_home, "w", encoding="utf-8", newline="").write(soul_new)
    io.open(sp_home, "w", encoding="utf-8", newline="").write(sp_new)
    for root, _dirs, files in os.walk(os.path.join(stage, "skills")):
        rel_root = os.path.relpath(root, stage)
        os.makedirs(os.path.join(home, rel_root), exist_ok=True)
        for f in files:
            shutil.copyfile(os.path.join(root, f), os.path.join(home, rel_root, f))
    print("installed into %s (SOUL.md, .claude/settings.json, skills/agent-team-dispatch/**)；bot.json 等未动；%s" % (home, dst_skill))
    print("SOUL.md 首行项目名＝%s；allow 共 %d 条，其中项目专属读规则 %d 条 %s；deny 共 %d 条，其中项目专属拒绝规则 %d 条 %s；ask 共 %d 条"
          % (filled.group(1) if filled else "<项目名>（未填实）", len(d_new["permissions"]["allow"]), len(kept), kept,
             len(d_new["permissions"]["deny"]), len(kept_d), kept_d, len(d_new["permissions"].get("ask", []))))
    return 0


def main():
    global ROOT
    mode, args = sys.argv[1], sys.argv[2:]
    if mode == "stage":
        ROOT, stage = args
        try:
            build(stage)
        except ValueError as e:  # 源头结构不合式（如手册节标题写不出装到哪）：报清楚、非零退出，不往下自检
            print("FAIL  " + str(e))
            print("SUMMARY pass=0 fail=1")
            sys.exit(1)
        ok, bad = check(stage)
    elif mode == "verify":
        ROOT, home = args
        ok, bad = check(home, installed=True)
    elif mode == "install":
        sys.exit(install(*args))
    else:
        print("unknown mode")
        sys.exit(2)
    for b_ in bad:
        print("FAIL  " + b_)
    print("SUMMARY pass=%d fail=%d" % (ok, len(bad)))
    sys.exit(1 if bad else 0)


main()
