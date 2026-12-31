# tools/run2-retro.py 现行为测试（子进程黑盒；合成输入内联，五例）
# MOCK-PENDING: 本文件的合成输入全是内联造的测试夹具，不读真实数据；已登记于仓库根的登记台账
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "run2-retro.py")


def run(*args) -> tuple[int, str, str]:
    p = subprocess.run([sys.executable, "-X", "utf8", "-I", TOOL, *args],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout.replace("\r\n", "\n"), p.stderr.replace("\r\n", "\n")


def write(path, records):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def line_starting(lines, prefix):
    got = [ln for ln in lines if ln.startswith(prefix)]
    if len(got) != 1:
        raise AssertionError("以 %r 开头的行应恰有一行，实得 %d 行" % (prefix, len(got)))
    return got[0]


USAGE = {"input_tokens": 10, "output_tokens": 5, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 100}


def tool_use(ts, tid, name, inp, mid):
    return {"type": "assistant", "timestamp": ts,
            "message": {"id": mid, "model": "glm-5.3", "usage": USAGE,
                        "content": [{"type": "tool_use", "id": tid, "name": name, "input": inp}]}}


def text_and_tool(ts, text, tid, name, inp, mid):
    return {"type": "assistant", "timestamp": ts,
            "message": {"id": mid, "model": "glm-5.3", "usage": USAGE,
                        "content": [{"type": "text", "text": text},
                                    {"type": "tool_use", "id": tid, "name": name, "input": inp}]}}


def text_only(ts, text, mid):
    return {"type": "assistant", "timestamp": ts,
            "message": {"id": mid, "model": "glm-5.3", "usage": USAGE,
                        "content": [{"type": "text", "text": text}]}}


def result(ts, tid, text, decision=None):
    rec = {"type": "user", "timestamp": ts,
           "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "content": text}]}}
    if decision:
        rec["permissionDecision"] = decision
    return rec


def human(ts, text):
    return {"type": "user", "timestamp": ts,
            "message": {"content": [{"type": "text", "text": text}]}}


def flags(tmp, start="2026-12-25T14:44", until=None):
    """新参数形态：--start/--until 时间窗＋--home/--wt/--main 三处路径旗标（路径只用于判写入位置，给临时目录即可）。"""
    out = ["--start", start]
    if until:
        out += ["--until", until]
    out += ["--home", os.path.join(tmp, "home") + "/", "--wt", os.path.join(tmp, "wt") + "/",
            "--main", os.path.join(tmp, "main") + "/"]
    return out


class Run2RetroTest(unittest.TestCase):
    def test_counts_dispatch_table_and_start_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, wdir = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "workers"))
            os.mkdir(wdir)
            write(disp, [
                tool_use("2026-12-25T14:40:00Z", "t0", "Bash", {"command": "git status"}, "m0"),             # 起始时间之前：不计
                result("2026-12-25T14:40:05Z", "t0", "clean", {"decision": "accept"}),
                text_and_tool("2026-12-25T14:45:00Z", "收到，开工。", "t1", "Bash",
                              {"command": "orca orchestration worker-start --model glm-5.3 --spec-file 派活/场二-json-03-实施.md"}, "m1"),
                result("2026-12-25T14:45:05Z", "t1", "taskId=task_abc123 dispatchId=ctx_0001 model=glm-5.3", {"decision": "accept"}),
                tool_use("2026-12-25T14:46:00Z", "t2", "Edit", {"file_path": "/tmp/mock-run2/x.md", "old_string": "a", "new_string": "b"}, "m2"),
                result("2026-12-25T14:46:05Z", "t2", "This operation was rejected",
                       {"decision": "reject", "reasonType": "rule", "source": "config", "ruleSource": "projectSettings"}),
                tool_use("2026-12-25T14:47:00Z", "t3", "Edit", {"file_path": "D:/mock/orca/chat-scratch/y.md", "old_string": "a", "new_string": "b"}, "m3"),
                result("2026-12-25T14:47:05Z", "t3", "<tool_use_error>String to replace not found in file.</tool_use_error>"),
                text_and_tool("2026-12-25T14:50:00Z", "已续派。", "t4", "Bash",
                              {"command": "orca orchestration send --to dispatch:ctx_0001 --type agent_mail --body 修一下"}, "m4"),
                result("2026-12-25T14:50:05Z", "t4", "accepted", {"decision": "accept"}),
            ])
            write(os.path.join(wdir, "w-aaaaaa.jsonl"), [
                human("2026-12-25T14:55:00Z", "角色：实施。Your task ID is: task_abc123"),
                tool_use("2026-12-25T14:55:10Z", "u1", "Read", {"file_path": "plan.md"}, "w1"),
                result("2026-12-25T14:55:15Z", "u1", "ok", {"decision": "accept"}),
            ])
            code, out_text, _ = run(outfile, *flags(tmp, until="2026-12-26T00:00:00"), disp, wdir)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertEqual(lines[0], "# window start=2026-12-25T14:44:00 until=2026-12-26T00:00:00")      # 首行逐字：时间窗（不足秒的给法补足到秒）
            self.assertEqual(lines[1], "======== 调度会话（dispatch；窗口 12-25 22:44:00 起）========")
            self.assertEqual(line_starting(lines, "响应 "),
                             "响应 4 次；token 合计 460（缓存读取 400 占 87.0%，输入 40，输出 20）；12-25 22:45:00→12-25 22:50:05；模型 glm-5.3×4")
            self.assertEqual(line_starting(lines, "发言里库主台词"),
                             "发言里库主台词 0 条（另有 Orca 自动插入的提醒／工人回执／技能清单 0 条）、调度文字发言 2 段、工具调用 4 次")
            self.assertEqual(line_starting(lines, "工具用量："), "工具用量：Bash×2、Edit×2")
            self.assertEqual(line_starting(lines, "权限判定："),
                             "权限判定：Bash×2、Edit｜reject/rule/config/projectSettings×1、Edit｜工具自己报错（非权限）×1")
            self.assertTrue(line_starting(lines, "被拒 ").startswith(
                "被拒 1 次；工具自己报错（非权限）1 次：12-25 22:47:05 Edit <tool_use_error>String to replace not found in file."))
            self.assertEqual(line_starting(lines, "编辑类工具写入位置："), "编辑类工具写入位置：临时目录×1、Orca 草稿区（chat-scratch）×1")
            self.assertEqual(line_starting(lines, "orca 命令："), "orca 命令：orca orchestration worker-start×1、orca orchestration send×1")
            i = lines.index("派工 2 次（新起 1、续派 1）：")
            self.assertEqual(lines[i + 1:i + 3], ["  12-25 22:45:00｜03 实施｜新起｜模型 glm-5.3｜task_abc123｜ctx_0001",
                                                  "  12-25 22:50:00｜?? ?｜续派｜模型 ?｜｜"])
            self.assertTrue(line_starting(lines, "-- w-aaaaaa｜").startswith("-- w-aaaaaa｜承担派活：03 实施｜角色线索「实施」｜"))
            self.assertEqual(line_starting(lines, "工人合计："), "工人合计：响应 1 次；token 115（缓存读取 100，输入 10，输出 5）")
            self.assertEqual(line_starting(lines, "全场合计"), "全场合计（调度＋工人）：响应 5 次；token 575（调度占 80%）")
            with io.open(outfile, encoding="utf-8") as f:
                self.assertEqual(f.read(), out_text)      # 输出文件与 stdout 同文（首行一样带着时间窗）

    def test_until_bounds_the_window_inclusively(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, wdir = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "workers"))
            os.mkdir(wdir)
            write(disp, [
                text_only("2026-12-25T14:45:00Z", "窗内发言。", "m1"),
                text_only("2026-12-25T15:30:00Z", "窗外发言，不计。", "m2"),
            ])
            write(os.path.join(wdir, "w-aaaaaa.jsonl"), [
                human("2026-12-25T14:50:00Z", "角色：实施。Your task ID is: task_abc123"),
                tool_use("2026-12-25T14:50:10Z", "u1", "Read", {"file_path": "plan.md"}, "w1"),
                result("2026-12-25T14:50:15Z", "u1", "ok", {"decision": "accept"}),
                tool_use("2026-12-25T15:30:00Z", "u2", "Read", {"file_path": "late.md"}, "w2"),   # 工人记录同样按 --until 截
                result("2026-12-25T15:30:05Z", "u2", "ok", {"decision": "accept"}),
            ])
            code, out_text, _ = run(outfile, *flags(tmp, start="2026-12-25T14:40", until="2026-12-25T15:00"), disp, wdir)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertEqual(lines[0], "# window start=2026-12-25T14:40:00 until=2026-12-25T15:00:00")
            self.assertEqual(line_starting(lines, "响应 "),
                             "响应 1 次；token 合计 115（缓存读取 100 占 87.0%，输入 10，输出 5）；12-25 22:45:00→12-25 22:45:00；模型 glm-5.3×1")
            i = lines.index("--- 时间线：库主台词与调度文字发言（每段取开头；Orca 自动插入的不列）---")
            self.assertEqual(lines[i + 1], "  12-25 22:45:00 调度：窗内发言。")
            self.assertEqual(lines[i + 2], "--- 调度会话里的空档（≥ 8 分钟）---")
            self.assertEqual(line_starting(lines, "工人合计："), "工人合计：响应 1 次；token 115（缓存读取 100，输入 10，输出 5）")
            self.assertEqual(line_starting(lines, "全场合计"), "全场合计（调度＋工人）：响应 2 次；token 230（调度占 50%）")

    def test_missing_required_flags_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, wdir = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "workers"))
            os.mkdir(wdir)
            write(disp, [text_only("2026-12-25T14:45:00Z", "x", "m1")])
            write(os.path.join(wdir, "w-aaaaaa.jsonl"), [human("2026-12-25T14:50:00Z", "hi")])
            code, _, err = run(outfile, "2026-12-25T14:44", disp, wdir)      # 旧位置参数形态：起始时间不再是位置参数，且必填旗标全缺 → 退非零
            self.assertNotEqual(code, 0)
            self.assertIn("required", err)
            self.assertIn("--start", err)
            code, _, err = run(outfile, "--home", tmp + "/h/", "--wt", tmp + "/w/", "--main", tmp + "/m/", disp, wdir)   # 只缺 --start：同样退非零
            self.assertNotEqual(code, 0)
            self.assertIn("--start", err)

    SPEECH_A = "需求「回看与代发工具入库」按设计稿办，测试只用标准库。"
    SPEECH_B = "停点②答复：不解除禁止项，照计划走。"

    def test_owner_speech_is_paired_with_the_send_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, ledger = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "ledger.md"))
            with io.open(ledger, "w", encoding="utf-8", newline="\n") as f:
                f.write("[2026-12-27 10:00:00] 发送｜agent-team-调度｜开头：" + self.SPEECH_A + "\n"
                        "[2026-12-27 10:30:00] 发送｜agent-team-调度｜开头：" + self.SPEECH_B + "\n")
            write(disp, [
                human("2026-12-27T02:00:40Z", self.SPEECH_A),                                    # 文本对、时间差不到 2 分钟 → 库主台词
                text_only("2026-12-27T02:04:10Z", "收到。", "m1"),
                human("2026-12-27T02:10:00Z", self.SPEECH_B),                                    # 文本对、时间差 20 分钟 → 不算
                human("2026-12-27T02:30:00Z", "[Orca: 这是自动提醒]\n\n[Payload: worker_done]"),  # 台账里没有 → 不算
                human("2026-12-27T02:31:30Z", "[Orca: 自动提醒]\n\n" + self.SPEECH_B),           # 剔掉 Orca 段后文本对、差 1.5 分钟 → 库主台词
            ])
            code, out_text, _ = run(outfile, *flags(tmp), disp, "--ledger", ledger)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertTrue(lines[0].startswith("# window start=2026-12-25T14:44:00 until="))    # 不带 --until：首行 until＝启动时刻
            self.assertEqual(line_starting(lines, "发言里库主台词"),
                             "发言里库主台词 2 条（另有 Orca 自动插入的提醒／工人回执／技能清单 2 条）、调度文字发言 1 段、工具调用 0 次")
            i = lines.index("--- 时间线：库主台词与调度文字发言（每段取开头；Orca 自动插入的不列）---")
            self.assertEqual(lines[i + 1:i + 4], ["  12-27 10:00:40 库主：" + self.SPEECH_A, "  12-27 10:04:10 调度：收到。",
                                                  "  12-27 10:31:30 库主：" + self.SPEECH_B])
            i = lines.index("--- 调度会话里的空档（≥ 8 分钟）---")                               # 3.5 分钟的空档不列，27 分钟的列
            self.assertEqual(lines[i + 1:i + 3], ["  12-27 10:04:10 → 12-27 10:31:30｜27 分钟",
                                                  "--- 交接耗时：工人交活（worker_done 到达）→ 调度下一次派工 ---"])

    def test_without_ledger_injection_is_judged_by_paragraph(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile = os.path.join(tmp, "dispatch.jsonl"), os.path.join(tmp, "out.txt")
            write(disp, [
                human("2026-12-27T02:00:40Z", "[Orca: 这是自动提醒]\n\n请按计划继续，测试只用标准库。"),                # 剔掉 Orca 段还剩库主的话 → 库主台词
                human("2026-12-27T02:10:00Z", "[Agent mail] task done\n\n──── From: orca_session_id:mock-0001"),  # 剔完为空 → 自动插入
            ])
            code, out_text, _ = run(outfile, *flags(tmp), disp)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertEqual(line_starting(lines, "发言里库主台词"),
                             "发言里库主台词 1 条（另有 Orca 自动插入的提醒／工人回执／技能清单 1 条）、调度文字发言 0 段、工具调用 0 次")
            i = lines.index("--- 时间线：库主台词与调度文字发言（每段取开头；Orca 自动插入的不列）---")
            self.assertEqual(lines[i + 1], "  12-27 10:00:40 库主：请按计划继续，测试只用标准库。")
