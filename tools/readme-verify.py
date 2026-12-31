# 入库件（tools/，2026-12-27 起，只读）：README 的事实核对——链接与路径都存在、不冒出私人信息、每条可机检的事实都在源头文件里找得到。不改任何文件。
# 用法：python -X utf8 -I readme-verify.py <agent-team 仓库根>
import io, os, re, subprocess, sys
root = sys.argv[1]
readme = io.open(os.path.join(root, "README.md"), encoding="utf-8").read()
ok_n = bad_n = 0


def say(cond, label):
    global ok_n, bad_n
    print(("PASS  " if cond else "FAIL  ") + label)
    ok_n, bad_n = ok_n + (1 if cond else 0), bad_n + (0 if cond else 1)


def read(rel):
    return io.open(os.path.join(root, rel), encoding="utf-8").read()


def tracked(*rel):
    return [l for l in subprocess.run(["git", "-c", "core.quotepath=false", "ls-files", *rel], cwd=root, capture_output=True).stdout.decode("utf-8").split("\n") if l]


# 1. 链接目标都存在
links = [m for m in re.findall(r"\]\(([^)]+)\)", readme) if not m.startswith("#")]
missing = sorted(set(t for t in links if not os.path.exists(os.path.join(root, t.split("#")[0]))))
say(not missing, "链接目标都存在（%d 个不同目标）%s" % (len(set(links)), "" if not missing else "缺：" + "、".join(missing)))
anchors = set(re.findall(r"\]\(#([^)]+)\)", readme))
heads = set(h.strip().lower() for h in re.findall(r"^##+ (.+)$", readme, re.M))
say(anchors <= heads, "页内锚点都对应一个标题：%s" % sorted(anchors))

# 2. 反引号里写的仓库路径都存在
tokens = set(re.findall(r"`([^`\n]+)`", readme))
known_top = ("团队/", "docs/", "templates/", "superpowers/", "任务卡/", ".claude/")
root_files = {"AGENTS.md", "流程契约.md", "CLAUDE.md"}
paths = [t for t in tokens if (t.startswith(known_top) or t in root_files) and "<" not in t and not t.endswith("…")
         and t not in (".claude/settings.json",)]  # .claude/settings.json 是装到 bot 家目录与目标项目的位置，不是本仓库的路径
miss = [p for p in paths if not os.path.exists(os.path.join(root, p.rstrip("/")))]
say(not miss and len(paths) >= 15, "反引号里的仓库路径都存在（%d 个）%s" % (len(paths), "" if not miss else "缺：" + "、".join(miss)))
# 家目录侧的路径不核存在，只核它们都带在装法表里
home_paths = sorted(t for t in tokens if t.startswith(("skills/", "references/", "SOUL.md", ".claude/settings.json")) or t in ("SOUL.md", "范式增补-BMAD.md", "范式增补-SP.md"))
say(len(home_paths) >= 6, "装法表里家目录侧的路径（%d 个）：%s" % (len(home_paths), "、".join(home_paths)))

# 3. 不冒出私人信息与内部名
leak = [w for w in ("jy238", "E:" + chr(92) + "AIProject", "E:/AIProject", "C:" + chr(92) + "Users", "session-meter", "task-jar", "web-strike", "vibe-methods", "@hotmail") if w in readme]
say(not leak, "README 不含本机路径、用户名、内部项目名%s" % ("" if not leak else "：" + "、".join(leak)))

# 4. 数字与条文对得上源头
team = tracked("团队")
say(len(team) == 19, "团队/ 共 19 件（实得 %d）" % len(team))
sp = [f for f in team if f.startswith("团队/角色任务书/") and "BMAD" not in f]
bm = [f for f in team if f.startswith("团队/角色任务书/BMAD-")]
say(len(sp) == 5 and len(bm) == 5, "角色任务书 SP 五份、BMAD 五份（实得 %d、%d）" % (len(sp), len(bm)))
conv = read("团队/调度约定.md")
nums = [int(m) for m in re.findall(r"^(\d+)\. \*\*", conv, re.M)]
core = [n for n in nums if n <= 14]
bmadd = [n for n in nums if 15 <= n <= 24]
spadd = [n for n in nums if 25 <= n <= 33]
say(core == list(range(1, 15)) and bmadd == list(range(15, 25)) and spadd == list(range(25, 34)),
    "调度约定条目＝核心 14、BMAD 增补 10、SP 增补 9（实得 %d、%d、%d）" % (len(core), len(bmadd), len(spadd)))
say("README 写「核心 14 条，加 BMAD 增补 10 条、SP 增补 9 条」" if "核心 14 条，加 BMAD 增补 10 条、SP 增补 9 条" in readme else "README 条数句缺失", "README 的条数句")

# 打包脚本按本脚本自身所在目录取（2026-12-26 条文分层）：隔离工作树里没有 .superpowers/，写死仓库根下的路径会崩
pack = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sp-bot-pack.py"), encoding="utf-8").read()
desc = "description: agent-team 调度运行规则——派活、对账、处理停点、代批权限、自检时必读"
say(desc in readme and desc in pack and "name: agent-team-dispatch" in readme, "SKILL.md 文件头的 name、description 两行与打包脚本里的逐字相同")

fmt = read("团队/派活说明格式.md")
for frag in ("文书 glm-5.3-flash", "计划、计划审查 glm-5.4", "实施默认 glm-5.3", "多文件协调 glm-5.4", "小改动的复审 glm-5.3-flash", "复杂改动 glm-5.4", "终审 glm-5.4", "收尾 glm-5.3"):
    say(frag in fmt, "SP 模型档在派活说明格式里：%s" % frag)
design = read("superpowers/design/2026-12-17-Orca调度bot与按角色派工-设计稿.md")
for frag in ("| 规划、切片 | glm-5.4 |", "| 建造 | glm-5.3-flash（点名升级 glm-5.3） |", "| 点票收尾、回顾 | glm-5.3 |", "### 模型分配·BMAD"):
    say(frag in design, "BMAD 模型档在设计稿里：%s" % frag)
say("| 调度 | glm-5.3（库主在 bot 设置里选） |" in design, "调度档在设计稿里：glm-5.3（bot 设置里选）")

steps = read("团队/接入步骤.md")
for frag in ("`orca repo add --path <项目路径>`", "repo_not_found", "名字用 `<项目名>-调度`", "关掉「巡视」", "「记忆维护」可留默认", "「允许协调者批准工作者权限」",
             "把工作者嵌套层数上限设为 1", "`Read(//<盘符小写>/<项目根路径>/**)`", "`Edit(//<盘符小写>/<项目根路径>/**)`", "三十一件 BMad 技能钉 v7.2.1",
             "`* text=auto eol=lf`", "并入，不覆盖项目已有键", "不要用「附加工作目录」代替", "这一条对项目里所有 Claude Code 会话生效", "「完全访问」"):
    say(frag in steps, "接入步骤里有：%s" % frag)
say("orca repo add --path <项目路径>" in readme and "`Read(//<盘符小写>/<项目根路径>/**)`" in readme and "`Edit(//<盘符小写>/<项目根路径>/**)`" in readme
    and "`Read(//d/work/my-app/**)`" in readme and "`Edit(//d/work/my-app/**)`" in readme, "README 里的命令与两行规则的写法与接入步骤逐字相同、示例盘符大小写一致")

agents = read("AGENTS.md")
for frag in ("1.4.313", "1.4.321", "2.1.348", "156,614,591", "96.6%", "307 次占 68%", "14 次派工", "10 个会话"):
    say(frag in agents, "参数卡里有读数：%s" % frag)
say("约 1.57 亿 token" in readme and "96.6%" in readme and "14 次派工、10 个工人会话" in readme, "README 的成本句与参数卡读数对得上")

ban = read("团队/禁止清单.md")
for n in range(1, 8):
    say(re.search(r"^%d\. " % n, ban.split("## 项目项")[0], re.M) is not None, "禁止清单固定项第 %d 条在位" % n)

# 5. 结构：代码围栏成对、mermaid 一块、标题层级
fences = len(re.findall(r"^```", readme, re.M))
say(fences % 2 == 0, "代码围栏成对（%d 行）" % fences)
say(readme.count("```mermaid") == 1, "mermaid 图恰一块")
say(not re.search(r"[ \t]+$", readme, re.M), "没有行尾空白")
say(b"\r" not in io.open(os.path.join(root, "README.md"), "rb").read(), "零回车符")
print("行数 %d，字节 %d" % (len(readme.split("\n")), len(readme.encode("utf-8"))))
print("SUMMARY pass=%d fail=%d" % (ok_n, bad_n))
sys.exit(1 if bad_n else 0)
