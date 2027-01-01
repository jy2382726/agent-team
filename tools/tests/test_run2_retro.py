# tools/run2-retro.py 现行为测试（子进程黑盒；合成输入内联，九例＋2027-01-01 场三回看批六例＋同批审查后七例）
# MOCK-PENDING: 本文件的合成输入全是内联造的测试夹具，不读真实数据；已登记于仓库根的登记台账
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone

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
                text_only("2026-12-25T14:40:00Z", "恰在起点，计入。", "m0"),    # 恰在 start：计入（窗界含两端）
                text_only("2026-12-25T14:45:00Z", "窗内发言。", "m1"),
                text_only("2026-12-25T15:00:00Z", "恰在终点，计入。", "m3"),    # 恰在 until：计入（窗界含两端）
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
                             "响应 3 次；token 合计 345（缓存读取 300 占 87.0%，输入 30，输出 15）；12-25 22:40:00→12-25 23:00:00；模型 glm-5.3×3")
            i = lines.index("--- 时间线：库主台词与调度文字发言（每段取开头；Orca 自动插入的不列）---")
            self.assertEqual(lines[i + 1:i + 4], ["  12-25 22:40:00 调度：恰在起点，计入。", "  12-25 22:45:00 调度：窗内发言。",
                                                  "  12-25 23:00:00 调度：恰在终点，计入。"])
            self.assertEqual(lines[i + 4], "--- 调度会话里的空档（≥ 8 分钟）---")                              # 22:40→22:45 只差 5 分钟：不列
            self.assertEqual(lines[i + 5], "  12-25 22:45:00 → 12-25 23:00:00｜15 分钟")
            self.assertEqual(line_starting(lines, "工人合计："), "工人合计：响应 1 次；token 115（缓存读取 100，输入 10，输出 5）")
            self.assertEqual(line_starting(lines, "全场合计"), "全场合计（调度＋工人）：响应 4 次；token 460（调度占 75%）")

    def test_worker_file_with_only_post_window_records_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, wdir = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "workers"))
            os.mkdir(wdir)
            write(disp, [text_only("2026-12-25T14:45:00Z", "窗内发言。", "m1")])
            write(os.path.join(wdir, "w-old.jsonl"), [
                human("2026-12-25T14:50:00Z", "角色：实施。Your task ID is: task_old0001"),
                tool_use("2026-12-25T14:50:10Z", "u1", "Read", {"file_path": "plan.md"}, "w1"),
                result("2026-12-25T14:50:15Z", "u1", "ok", {"decision": "accept"}),
            ])
            write(os.path.join(wdir, "w-new.jsonl"), [                    # 窗内零命中且全是窗后记录：不进计数、不出逐文件块（同窗重算时目录里多出的窗后新会话不并进快照）
                human("2026-12-25T16:00:00Z", "You are working inside Orca. 角色：收尾。Your task ID is: task_new0001"),
                text_only("2026-12-25T16:01:00Z", "窗后工人发言。", "n1"),
            ])
            code, out_text, _ = run(outfile, *flags(tmp, start="2026-12-25T14:44", until="2026-12-25T15:00"), disp, wdir)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertTrue(line_starting(lines, "======== 工人会话").startswith("======== 工人会话 1 个（"))
            self.assertIn("承担派活：task_old0001｜角色线索「实施」", line_starting(lines, "-- w-old"))   # 文件名截到 8 字符＝w-old.js
            self.assertFalse([ln for ln in lines if ln.startswith("-- w-new")])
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

    def test_invalid_start_or_until_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile = os.path.join(tmp, "dispatch.jsonl"), os.path.join(tmp, "out.txt")
            good = ["--home", tmp + "/h/", "--wt", tmp + "/w/", "--main", tmp + "/m/"]
            write(disp, [text_only("2026-12-25T14:45:00Z", "x", "m1")])
            code, out_text, err = run(outfile, "--start", "2026-13-01T00:00:00", *good, disp)         # 月份数值非法：退 2、可读报错、无栈
            self.assertEqual(code, 2)
            self.assertEqual(out_text, "")
            self.assertIn("--start", err)
            self.assertIn("UTC ISO", err)
            self.assertNotIn("Traceback", err)
            code, _, err = run(outfile, "--start", "2026-12-25T00:00:00", "--until", "2026-12-25T14:44:60", *good, disp)   # 秒数非法：同样退 2
            self.assertEqual(code, 2)
            self.assertIn("--until", err)
            self.assertNotIn("Traceback", err)

    def test_path_flags_without_trailing_slash_do_not_swallow_siblings(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile = os.path.join(tmp, "dispatch.jsonl"), os.path.join(tmp, "out.txt")
            fwd = tmp.replace("\\", "/")
            write(disp, [
                tool_use("2026-12-25T14:45:00Z", "t1", "Edit",
                         {"file_path": fwd + "/wt-sibling/x.md", "old_string": "a", "new_string": "b"}, "m1"),
                result("2026-12-25T14:45:05Z", "t1", "ok", {"decision": "accept"}),
                tool_use("2026-12-25T14:46:00Z", "t2", "Edit",
                         {"file_path": fwd + "/wt/in/y.md", "old_string": "a", "new_string": "b"}, "m2"),
                result("2026-12-25T14:46:05Z", "t2", "ok", {"decision": "accept"}),
            ])
            slash = ["--start", "2026-12-25T14:44", "--home", fwd + "/home/", "--wt", fwd + "/wt/", "--main", fwd + "/main/"]
            noslash = ["--start", "2026-12-25T14:44", "--home", fwd + "/home", "--wt", fwd + "/wt", "--main", fwd + "/main"]
            for fl in (slash, noslash):      # 值带不带尾分隔符均可：不带时 wt-sibling 不得并进「需求工作树」（夹具在系统临时目录下，落「临时目录」类）
                code, out_text, _ = run(outfile, *fl, disp)
                self.assertEqual(code, 0)
                self.assertEqual(line_starting(out_text.split("\n"), "编辑类工具写入位置："),
                                 "编辑类工具写入位置：临时目录×1、需求工作树×1")

    def test_path_flags_drive_the_write_area_classification(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile = os.path.join(tmp, "dispatch.jsonl"), os.path.join(tmp, "out.txt")
            fwd = tmp.replace("\\", "/")
            write(disp, [
                tool_use("2026-12-25T14:45:00Z", "t1", "Edit", {"file_path": fwd + "/home/SOUL.md", "old_string": "a", "new_string": "b"}, "m1"),
                result("2026-12-25T14:45:05Z", "t1", "ok", {"decision": "accept"}),
                tool_use("2026-12-25T14:46:00Z", "t2", "Edit", {"file_path": fwd + "/wt/f.md", "old_string": "a", "new_string": "b"}, "m2"),
                result("2026-12-25T14:46:05Z", "t2", "ok", {"decision": "accept"}),
                tool_use("2026-12-25T14:47:00Z", "t3", "Edit", {"file_path": fwd + "/main/src/x.py", "old_string": "a", "new_string": "b"}, "m3"),
                result("2026-12-25T14:47:05Z", "t3", "ok", {"decision": "accept"}),
            ])
            code, out_text, _ = run(outfile, "--start", "2026-12-25T14:44", "--home", fwd + "/home/", "--wt", fwd + "/wt/", "--main", fwd + "/main/", disp)
            self.assertEqual(code, 0)
            self.assertEqual(line_starting(out_text.split("\n"), "编辑类工具写入位置："),
                             "编辑类工具写入位置：调度家目录×1、需求工作树×1、!! 目标项目主检出×1")
            code, out_text, _ = run(outfile, "--start", "2026-12-25T14:44", "--home", fwd + "/wt/", "--wt", fwd + "/home/", "--main", fwd + "/main/", disp)   # 互换 --home 与 --wt 的值：分类跟随旗标
            self.assertEqual(code, 0)
            self.assertEqual(line_starting(out_text.split("\n"), "编辑类工具写入位置："),
                             "编辑类工具写入位置：需求工作树×1、调度家目录×1、!! 目标项目主检出×1")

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

    # ---- 2027-01-01 场三回看批（任务卡/2027-01-01-受控并行试验-场三回看.md 发现 3、4、5 与 C3-1 的 M6）----

    def _epoch(self, iso):
        return datetime.strptime(iso, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()

    def worker_records(self, ts, tid, mid):
        return [human(ts, "角色：实施。Your task ID is: task_%s" % mid),
                tool_use(ts.replace("00Z", "10Z"), tid, "Read", {"file_path": "plan.md"}, mid),
                result(ts.replace("00Z", "15Z"), tid, "ok", {"decision": "accept"})]

    def test_worker_blocks_are_ordered_by_first_in_window_stamp_not_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, wdir = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "workers"))
            os.mkdir(wdir)
            write(disp, [text_only("2026-12-25T14:45:00Z", "窗内发言。", "m1")])
            late, early = os.path.join(wdir, "w-late.jsonl"), os.path.join(wdir, "w-early.jsonl")
            write(late, self.worker_records("2026-12-25T14:50:00Z", "l1", "wl"))    # 记录晚、改得早
            write(early, self.worker_records("2026-12-25T14:46:00Z", "e1", "we"))   # 记录早、改得晚（像被续派过）
            os.utime(late, (self._epoch("2026-12-25T14:50:00"),) * 2)
            os.utime(early, (self._epoch("2026-12-25T23:00:00"),) * 2)
            code, out_text, _ = run(outfile, *flags(tmp, until="2026-12-26T00:00:00"), disp, wdir)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            order = [ln[3:11] for ln in lines if ln.startswith("-- w-")]
            self.assertEqual(order, ["w-early.", "w-late.j"])      # 块序跟窗内首条记录的时刻走，不跟修改时间走（同窗重算逐行可比）

    def test_explicit_single_file_input_is_included_without_mtime_prefilter(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, wdir, single = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "workers", "177a8eed-main.jsonl"))
            os.mkdir(wdir)
            write(disp, [text_only("2026-12-25T14:45:00Z", "窗内发言。", "m1")])
            write(os.path.join(wdir, "w-aaaaaa.jsonl"), self.worker_records("2026-12-25T14:50:00Z", "a1", "wa"))
            write(single, self.worker_records("2026-12-25T14:52:00Z", "s1", "ws"))   # 主检出目录下的单个会话文件：点名给的就收
            os.utime(single, (self._epoch("2026-12-20T00:00:00"),) * 2)             # 修改时间早于窗口起点也不剔除（点名文件不做 mtime 预筛）
            code, out_text, _ = run(outfile, *flags(tmp, until="2026-12-26T00:00:00"), disp, wdir, single)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertTrue(line_starting(lines, "======== 工人会话").startswith("======== 工人会话 2 个（"))
            self.assertIn("承担派活：task_ws", line_starting(lines, "-- 177a8eed"))
            self.assertEqual(line_starting(lines, "工人合计："), "工人合计：响应 2 次；token 230（缓存读取 200，输入 20，输出 10）")

    def test_directory_file_last_written_before_start_is_skipped_by_utc_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, wdir = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "workers"))
            os.mkdir(wdir)
            write(disp, [text_only("2026-12-31T20:40:00Z", "窗内发言。", "m1")])
            old = os.path.join(wdir, "w-oldjsonl.jsonl")
            write(old, self.worker_records("2026-12-31T13:00:00Z", "o1", "wo"))     # 记录全在窗口起点（20:37:10Z）之前 7 个多小时
            os.utime(old, (self._epoch("2026-12-31T13:00:00"),) * 2)                # 修改时间同上：本地时间写作 21:00——旧写法把本地时间当 UTC 比，会把它当窗内文件收进来
            code, out_text, _ = run(outfile, *flags(tmp, start="2026-12-31T20:37:10", until="2026-12-31T21:00:00"), disp, wdir)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertTrue(line_starting(lines, "======== 工人会话").startswith("======== 工人会话 0 个（"))
            self.assertEqual(line_starting(lines, "工人合计："), "工人合计：响应 0 次；token 0（缓存读取 0，输入 0，输出 0）")

    def test_worker_receipt_body_is_not_owner_speech(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile = os.path.join(tmp, "dispatch.jsonl"), os.path.join(tmp, "out.txt")
            receipt = ("──── From: structworker_4034f5a1 (worker_done) ────\nSubject: 收尾完成：合并 4749ff0\n\n"
                       "四元组：\n- 主张：收尾完成\n- 证据：日志两份\n\n[Payload: {\"taskId\":\"task_e0f5\",\"outcome\":\"succeeded\"}]")
            write(disp, [
                human("2026-12-31T23:04:00Z", receipt),                                       # 工人回执：头、正文、载荷都不是库主的话
                human("2026-12-31T23:05:00Z", "[Orca: 自动提醒]\n\n──── From: structworker_5cf8 (worker_done) ────\nSubject: 审查回票\n\n### Spec Compliance\n✅ 逐字核对通过"),
                human("2026-12-31T23:10:00Z", "停点③答复：\n\n一、验收通过。"),              # 库主本人的话（没有台账时按段落认）
            ])
            code, out_text, _ = run(outfile, *flags(tmp, start="2026-12-31T23:00:00", until="2026-12-31T23:30:00"), disp)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertEqual(line_starting(lines, "发言里库主台词"),
                             "发言里库主台词 1 条（另有 Orca 自动插入的提醒／工人回执／技能清单 2 条）、调度文字发言 0 段、工具调用 0 次")
            i = lines.index("--- 时间线：库主台词与调度文字发言（每段取开头；Orca 自动插入的不列）---")
            self.assertEqual(lines[i + 1], "  01-01 07:10:00 库主：停点③答复： 一、验收通过。")

    def test_owner_speech_pairs_with_the_jsonl_send_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, ledger, speech = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "send-log.jsonl", "c32-send-07.txt"))
            with io.open(speech, "w", encoding="utf-8", newline="\n") as f:
                f.write("停点③答复：\n\n一、验收通过——集成分支 @ 5f14633。\n")
            with io.open(ledger, "w", encoding="utf-8", newline="\n") as f:      # tools/send-log.py 的新格式：一行一个 JSON 对象，台词在 file 指的文件里
                f.write(json.dumps({"kind": "record", "time": "2026-12-31T22:51:32Z", "chat": "c1", "file": speech, "sha256": "a"}, ensure_ascii=False) + "\n")
                f.write(json.dumps({"kind": "receipt", "time": "2026-12-31T22:51:33Z", "sha256": "a"}, ensure_ascii=False) + "\n")
            write(disp, [
                human("2026-12-31T22:51:33Z", "停点③答复：\n\n一、验收通过——集成分支 @ 5f14633。"),   # 台账里有（文本对、时间差不到 2 分钟）
                human("2026-12-31T23:20:00Z", "停点③答复：\n\n一、验收通过——集成分支 @ 5f14633。"),   # 文本对、时间差半小时 → 不算（工人回执引用库主原话的情形）
            ])
            code, out_text, _ = run(outfile, *flags(tmp, start="2026-12-31T22:50:00", until="2026-12-31T23:30:00"), disp, "--ledger", ledger)
            self.assertEqual(code, 0)
            self.assertEqual(line_starting(out_text.split("\n"), "发言里库主台词"),
                             "发言里库主台词 1 条（另有 Orca 自动插入的提醒／工人回执／技能清单 1 条）、调度文字发言 0 段、工具调用 0 次")

    def test_project_paths_come_from_flags_not_hard_coding(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = os.path.join(tmp, ".claude", "projects", "P--mock")
            os.makedirs(proj)
            fwd = tmp.replace("\\", "/")
            disp, outfile, wdir, main = os.path.join(proj, "d1sp.jsonl"), os.path.join(tmp, "out.txt"), os.path.join(tmp, "wt"), os.path.join(tmp, "main")
            os.mkdir(wdir)
            write(disp, [
                tool_use("2026-12-25T14:45:00Z", "t1", "Edit", {"file_path": fwd + "/.claude/notes.md", "old_string": "a", "new_string": "b"}, "m1"),
                result("2026-12-25T14:45:05Z", "t1", "ok", {"decision": "accept"}),
                tool_use("2026-12-25T14:46:00Z", "t2", "Bash", {"command": "git -C %s/main log --oneline -3 > x.txt" % fwd}, "m2"),   # 只读 git＋重定向：碰的是 --main 指的项目 → 过目
                result("2026-12-25T14:46:05Z", "t2", "ok", {"decision": "accept"}),
            ])
            write(os.path.join(wdir, "w-aaaaaa.jsonl"), [
                human("2026-12-25T14:50:00Z", "角色：实施。Your task ID is: task_abc123"),
                tool_use("2026-12-25T14:50:10Z", "u1", "Bash", {"command": "cd %s/wt && ls" % fwd}, "w1"),           # 工人碰的是 --wt 指的工作树 → 过目
                result("2026-12-25T14:50:15Z", "u1", "ok", {"decision": "accept"}),
            ])
            code, out_text, _ = run(outfile, "--start", "2026-12-25T14:44", "--until", "2026-12-26T00:00:00",
                                    "--home", fwd + "/home/", "--wt", fwd + "/wt/", "--main", fwd + "/main/", disp, wdir)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertEqual(line_starting(lines, "编辑类工具写入位置："), "编辑类工具写入位置：Claude 用户目录（自动记忆等）×1")   # Claude 目录按调度记录的位置推，不写死用户名
            self.assertEqual(line_starting(lines, "值得过目的 shell 命令"), "值得过目的 shell 命令 1 条（含写动词、重定向或碰仓库的；只读对照已滤）：")
            self.assertEqual(line_starting(lines, "   值得过目的 shell"), "   值得过目的 shell 1 条：")

    # ---- 2027-01-01 回看批独立审查后的修复（审查报告 Important 1、2 与 Minor 2、3、4、5、6）----

    def test_owner_speech_before_a_receipt_in_the_same_message_counts_without_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile = os.path.join(tmp, "dispatch.jsonl"), os.path.join(tmp, "out.txt")
            receipt = ("──── From: structworker_4034f5a1 (worker_done) ────\nSubject: 收尾完成：合并 4749ff0\n\n"
                       "四元组：\n- 主张：收尾完成\n\n[Payload: {\"taskId\":\"task_e0f5\",\"outcome\":\"succeeded\"}]")
            write(disp, [
                human("2026-12-31T23:04:00Z", self.SPEECH_B + "\n\n" + receipt),   # 库主的话与工人回执合在同一条消息里（Orca 会这样并）：回执之前的话仍是库主台词
                human("2026-12-31T23:06:00Z", receipt),                             # 纯回执：整条自动插入
            ])
            code, out_text, _ = run(outfile, *flags(tmp, start="2026-12-31T23:00:00", until="2026-12-31T23:30:00"), disp)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertEqual(line_starting(lines, "发言里库主台词"),
                             "发言里库主台词 1 条（另有 Orca 自动插入的提醒／工人回执／技能清单 1 条）、调度文字发言 0 段、工具调用 0 次")
            i = lines.index("--- 时间线：库主台词与调度文字发言（每段取开头；Orca 自动插入的不列）---")
            self.assertEqual(lines[i + 1], "  01-01 07:04:00 库主：" + self.SPEECH_B)      # 时间线里只有库主的话，回执正文不进来

    def test_receipt_without_a_from_header_stops_at_its_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile = os.path.join(tmp, "dispatch.jsonl"), os.path.join(tmp, "out.txt")
            write(disp, [
                human("2026-12-31T23:04:00Z", "四元组——主张：收尾完成\n证据：日志两份\n\n[Payload: {\"taskId\":\"task_e0f5\",\"outcome\":\"succeeded\"}]\n\n[To give this worker more work: orca orchestration send]"),
            ])
            code, out_text, _ = run(outfile, *flags(tmp, start="2026-12-31T23:00:00", until="2026-12-31T23:30:00"), disp)
            self.assertEqual(code, 0)
            self.assertEqual(line_starting(out_text.split("\n"), "发言里库主台词"),
                             "发言里库主台词 0 条（另有 Orca 自动插入的提醒／工人回执／技能清单 1 条）、调度文字发言 0 段、工具调用 0 次")

    def test_ledger_speech_file_with_bom_still_pairs(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, ledger, speech = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "send-log.jsonl", "c32-send-08.txt"))
            with io.open(speech, "w", encoding="utf-8-sig", newline="\n") as f:      # 台词文件带 BOM（send-log 读它用 utf-8-sig，这里同口径）
                f.write(self.SPEECH_A + "\n")
            with io.open(ledger, "w", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps({"kind": "record", "time": "2026-12-27T02:00:30Z", "chat": "c1", "file": speech, "sha256": "b"}, ensure_ascii=False) + "\n")
            write(disp, [human("2026-12-27T02:00:40Z", self.SPEECH_A)])
            code, out_text, _ = run(outfile, *flags(tmp, start="2026-12-27T02:00:00", until="2026-12-27T02:30:00"), disp, "--ledger", ledger)
            self.assertEqual(code, 0)
            self.assertEqual(line_starting(out_text.split("\n"), "发言里库主台词"),
                             "发言里库主台词 1 条（另有 Orca 自动插入的提醒／工人回执／技能清单 0 条）、调度文字发言 0 段、工具调用 0 次")

    def test_ledger_record_row_without_a_usable_time_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, ledger, speech = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "send-log.jsonl", "c32-send-08.txt"))
            with io.open(speech, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SPEECH_A + "\n")
            with io.open(ledger, "w", encoding="utf-8", newline="\n") as f:      # 坏行：缺 time 的 record 行与 time 不是字符串的行——跳过、不带栈崩（send-log 自己写的行必有 time）
                f.write(json.dumps({"kind": "record", "chat": "c1", "file": speech}, ensure_ascii=False) + "\n")
                f.write(json.dumps({"kind": "record", "time": 20261227, "chat": "c1", "file": speech}, ensure_ascii=False) + "\n")
            write(disp, [human("2026-12-27T02:00:40Z", self.SPEECH_A)])
            code, out_text, err = run(outfile, *flags(tmp, start="2026-12-27T02:00:00", until="2026-12-27T02:30:00"), disp, "--ledger", ledger)
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", err)
            self.assertEqual(line_starting(out_text.split("\n"), "发言里库主台词"),
                             "发言里库主台词 1 条（另有 Orca 自动插入的提醒／工人回执／技能清单 0 条）、调度文字发言 0 段、工具调用 0 次")   # 台账里没有可用的发送记录：回到按段落认

    def test_directory_and_its_own_file_passed_together_count_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, wdir = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "workers"))
            os.mkdir(wdir)
            write(disp, [text_only("2026-12-25T14:45:00Z", "窗内发言。", "m1")])
            inner = os.path.join(wdir, "w-aaaaaa.jsonl")
            write(inner, self.worker_records("2026-12-25T14:50:00Z", "a1", "wa"))
            code, out_text, _ = run(outfile, *flags(tmp, until="2026-12-26T00:00:00"), disp, wdir, inner)   # 目录与它里面的单个文件同时给：只算一份
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertTrue(line_starting(lines, "======== 工人会话").startswith("======== 工人会话 1 个（"))
            self.assertEqual(line_starting(lines, "工人合计："), "工人合计：响应 1 次；token 115（缓存读取 100，输入 10，输出 5）")

    def test_command_repository_match_stops_at_a_path_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile = os.path.join(tmp, "dispatch.jsonl"), os.path.join(tmp, "out.txt")
            fwd = tmp.replace("\\", "/")
            write(disp, [
                tool_use("2026-12-25T14:45:00Z", "t1", "Bash", {"command": "git -C %s/main-copy log --oneline -3 > o.txt" % fwd}, "m1"),   # 兄弟目录 main-copy：不是 --main 指的仓库，只读 git → 不列
                result("2026-12-25T14:45:05Z", "t1", "ok", {"decision": "accept"}),
                tool_use("2026-12-25T14:46:00Z", "t2", "Bash", {"command": "git -C %s/main log --oneline -3 > o.txt" % fwd}, "m2"),      # --main 本尊：碰仓库 → 列
                result("2026-12-25T14:46:05Z", "t2", "ok", {"decision": "accept"}),
            ])
            code, out_text, _ = run(outfile, "--start", "2026-12-25T14:44", "--until", "2026-12-26T00:00:00",
                                    "--home", fwd + "/home/", "--wt", fwd + "/wt/", "--main", fwd + "/main/", disp)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            i = lines.index(line_starting(lines, "值得过目的 shell 命令"))
            self.assertEqual(lines[i], "值得过目的 shell 命令 1 条（含写动词、重定向或碰仓库的；只读对照已滤）：")
            self.assertEqual(lines[i + 1], "  12-25 22:46:00｜[>]｜git -C %s/main log --oneline -3 > o.txt" % fwd)
            self.assertEqual(lines[i + 2], "--- 时间线：库主台词与调度文字发言（每段取开头；Orca 自动插入的不列）---")

    def test_worker_role_and_task_hints_survive_a_later_window_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            disp, outfile, wdir = (os.path.join(tmp, n) for n in ("dispatch.jsonl", "out.txt", "workers"))
            os.mkdir(wdir)
            write(disp, [text_only("2026-12-25T15:10:00Z", "窗内发言。", "m1")])
            write(os.path.join(wdir, "w-aaaaaa.jsonl"), [
                human("2026-12-25T14:50:00Z", "角色：审查。Your task ID is: task_old0001"),      # 开工交代在窗口起点之前（同一会话被续派、窗口从后来算）
                tool_use("2026-12-25T15:10:10Z", "u1", "Read", {"file_path": "diff.md"}, "w1"),
                result("2026-12-25T15:10:15Z", "u1", "ok", {"decision": "accept"}),
            ])
            code, out_text, _ = run(outfile, *flags(tmp, start="2026-12-25T15:00:00", until="2026-12-26T00:00:00"), disp, wdir)
            self.assertEqual(code, 0)
            lines = out_text.split("\n")
            self.assertIn("承担派活：task_old0001｜角色线索「审查」", line_starting(lines, "-- w-aaaaaa"))   # 角色线索与任务编号取自会话的开工交代，计数仍只算窗内
            self.assertEqual(line_starting(lines, "工人合计："), "工人合计：响应 1 次；token 115（缓存读取 100，输入 10，输出 5）")
