# 装机脚本 install／verify 的边界测试（入库件，2026-12-27 起在 tools/；2026-12-25 独立审查 Important 1 与 Minor 3 的处置证据）。
# 用法：python -X utf8 -I fullaccess-pack-tests.py <工作树> <输出目录>
#   装机脚本按本文件所在目录找；<输出目录> 放临时家目录与打包目录（给 git 忽略路径，别给 tools/）。
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys

WT, VD = sys.argv[1], sys.argv[2]
PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sp-bot-pack.py")
STAGE = os.path.join(VD, "fullaccess-packtest-stage")
BASE = os.path.join(VD, "fullaccess-packtest")
PY = ["python", "-X", "utf8", "-I"]


def run(*cmd):
    r = subprocess.run(list(cmd), capture_output=True)
    return r.returncode, r.stdout.decode("utf-8", errors="replace")


def sha(p):
    return hashlib.sha256(io.open(p, "rb").read()).hexdigest()


def home(name, allow_extra=(), deny_extra=(), ask_extra=()):
    """最小家目录：只有一份由源头派生的 .claude/settings.json（可加行）。"""
    h = os.path.join(BASE, name)
    shutil.rmtree(h, ignore_errors=True)
    os.makedirs(os.path.join(h, ".claude"))
    d = json.loads(io.open(os.path.join(WT, "团队", "接入材料", "settings.dispatch.json"), encoding="utf-8").read())
    d["permissions"]["allow"] += list(allow_extra)
    d["permissions"]["deny"] += list(deny_extra)
    d["permissions"]["ask"] += list(ask_extra)
    io.open(os.path.join(h, ".claude", "settings.json"), "w", encoding="utf-8", newline="").write(
        json.dumps(d, indent=2, ensure_ascii=False) + "\n")
    return h


ok, bad = 0, []


def say(cond, label):
    global ok
    print(("PASS  " if cond else "FAIL  ") + label)
    if cond:
        ok += 1
    else:
        bad.append(label)


shutil.rmtree(STAGE, ignore_errors=True)
shutil.rmtree(BASE, ignore_errors=True)
code, out = run(*PY, PACK, "stage", WT, STAGE)
say(code == 0 and "fail=0" in out, "打包自检通过（%s）" % [l for l in out.split("\n") if l.startswith("SUMMARY")])

# T1 盘符形式的项目行也要带着走（接入步骤「定档检查」的备选写法）
h = home("t1", ["Read(E:/AIProject/session-meter/**)"], ["Edit(E:/AIProject/session-meter/**)"])
code, out = run(*PY, PACK, "install", STAGE, h)
say(code == 0 and "项目专属读规则 1 条 ['Read(E:/AIProject/session-meter/**)']" in out
    and "项目专属拒绝规则 1 条 ['Edit(E:/AIProject/session-meter/**)']" in out, "T1 盘符形式的项目读规则与拒绝规则都带过去（%s）" % out.strip().split("\n")[-1][:120])
code, out = run(*PY, PACK, "verify", WT, h)
say(code == 0 and "fail=0" in out, "T1 装后 verify 全绿（%s）" % [l for l in out.split("\n") if l.startswith("SUMMARY")])

# T2 不认识的规则：拒绝装机、一个字节都不写
h = home("t2", ["Bash(foo bar)"])
before = {p: sha(os.path.join(h, p)) for p in (".claude/settings.json",)}
code, out = run(*PY, PACK, "install", STAGE, h)
after = {p: sha(os.path.join(h, p)) for p in (".claude/settings.json",)}
say(code == 2 and "REFUSE" in out and "'Bash(foo bar)'" in out, "T2 装前有不认识的放行规则：拒绝装机、退出码 2、点名该规则")
say(before == after and not os.path.exists(os.path.join(h, "skills")), "T2 拒绝时什么都没写（设置件字节未变、skills 未落）")

# T3 不认识的规则出现在 deny 里（最危险：丢的是闸）。注：`Edit(//…/**)`、`Edit(~/…/**)`、`Edit(<盘符>:/…/**)` 三种形状按定义就是项目行，会被带着走（T1），这里用别的形状
h = home("t3", (), ["Edit(./secret/**)"])
code, out = run(*PY, PACK, "install", STAGE, h)
say(code == 2 and "REFUSE" in out and "Edit(./secret/**)" in out and not os.path.exists(os.path.join(h, "skills")),
    "T3 装前有不认识的拒绝规则（Edit(./secret/**)）：同样拒绝装机")
h = home("t3b", (), ["Edit(~/elsewhere/**)"])
code, out = run(*PY, PACK, "install", STAGE, h)
inst = json.loads(io.open(os.path.join(h, ".claude", "settings.json"), encoding="utf-8").read())["permissions"] if code == 0 else {}
say(code == 0 and "Edit(~/elsewhere/**)" in inst.get("deny", []) and len(inst.get("deny", [])) == 23,
    "T3b 家目录形状的规则视为项目行、带着走不丢（deny 共 %d 条；2026-12-29 起源头 22＋项目行 1＝23）" % len(inst.get("deny", [])))

# T4 项目行重复：install 去重后带走；verify 对残留的重复报红
h = home("t4", ["Read(//e/AIProject/session-meter/**)", "Read(//e/AIProject/session-meter/**)"])
code, out = run(*PY, PACK, "install", STAGE, h, "Edit(//e/AIProject/session-meter/**)")
inst = json.loads(io.open(os.path.join(h, ".claude", "settings.json"), encoding="utf-8").read())["permissions"]
say(code == 0 and inst["allow"].count("Read(//e/AIProject/session-meter/**)") == 1 and len(inst["allow"]) == 47,
    "T4 装前重复的项目读规则：装后只剩一条（allow 共 %d 条）" % len(inst["allow"]))
code, out = run(*PY, PACK, "verify", WT, h)
say(code == 0 and "fail=0" in out, "T4 装后 verify 全绿（%s）" % [l for l in out.split("\n") if l.startswith("SUMMARY")])
inst["allow"].append("Read(//e/AIProject/session-meter/**)")
io.open(os.path.join(h, ".claude", "settings.json"), "w", encoding="utf-8", newline="").write(
    json.dumps({"permissions": inst}, indent=2, ensure_ascii=False) + "\n")
code, out = run(*PY, PACK, "verify", WT, h)
say(code != 0 and "装后的放行与拒绝清单内无重复条目" in out, "T4 人为造出重复后：verify 报红（审查 Minor 3）")

# T5 项目拒绝规则写法不对：拒绝、不写
h = home("t5")
code, out = run(*PY, PACK, "install", STAGE, h, "Edit(e/AIProject/session-meter/**)")
say(code == 2 and "写法不对" in out and not os.path.exists(os.path.join(h, "skills")), "T5 项目拒绝规则写法不对：拒绝装机")

# T6 常规路径：装前是「本批之前的家目录形状」——由当前源头派生（放行加一条项目读规则、先问去掉 branch 两条、拒绝去掉全部 Edit 行），再给项目拒绝规则
h = home("t6", ["Read(//e/AIProject/session-meter/**)"])
src_old = json.loads(io.open(os.path.join(WT, "团队", "接入材料", "settings.dispatch.json"), encoding="utf-8").read())["permissions"]
src_old["ask"] = [r for r in src_old["ask"] if "branch" not in r]
src_old["deny"] = [r for r in src_old["deny"] if not r.startswith("Edit(")]
src_old["allow"].append("Read(//e/AIProject/session-meter/**)")
io.open(os.path.join(h, ".claude", "settings.json"), "w", encoding="utf-8", newline="").write(
    json.dumps({"permissions": src_old}, indent=2, ensure_ascii=False) + "\n")
code, out = run(*PY, PACK, "install", STAGE, h, "Edit(//e/AIProject/session-meter/**)")
inst = json.loads(io.open(os.path.join(h, ".claude", "settings.json"), encoding="utf-8").read())["permissions"]
say(code == 0 and (len(inst["allow"]), len(inst["ask"]), len(inst["deny"])) == (47, 28, 23),
    "T6 常规路径：装后 allow／ask／deny＝%d／%d／%d（2026-12-29 起 deny 23：多 uv lock* 一条）" % (len(inst["allow"]), len(inst["ask"]), len(inst["deny"])))
code, out = run(*PY, PACK, "verify", WT, h)
say(code == 0 and "fail=0" in out, "T6 装后 verify 全绿（%s）" % [l for l in out.split("\n") if l.startswith("SUMMARY")])

# T7 装前设置件不是合法 JSON：不覆盖
h = home("t7")
io.open(os.path.join(h, ".claude", "settings.json"), "w", encoding="utf-8", newline="").write("{坏了")
code, out = run(*PY, PACK, "install", STAGE, h)
say(code == 2 and "不是合法 JSON" in out and io.open(os.path.join(h, ".claude", "settings.json"), encoding="utf-8").read() == "{坏了",
    "T7 装前设置件不是合法 JSON：拒绝装机、原文件未动")

print("SUMMARY pass=%d fail=%d" % (ok, len(bad)))
sys.exit(1 if bad else 0)
