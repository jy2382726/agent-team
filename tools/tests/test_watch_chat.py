# tools/watch-chat.py 测试（子进程黑盒＋假轮询源，不调真 Orca；合成输入内联，十一例）
# MOCK-PENDING: 本文件的合成输入全是内联造的测试夹具，不读真实数据；已登记于仓库根的登记台账
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "watch-chat.py")


def line_starting(lines, prefix):
    got = [ln for ln in lines if ln.startswith(prefix)]
    if len(got) != 1:
        raise AssertionError("以 %r 开头的行应恰有一行，实得 %d 行" % (prefix, len(got)))
    return got[0]


# 假轮询源（顶替 orca agent read）：每被调一次记一次数，按调用序号吐出一份快照；最后一份之后反复吐最后一份。
# 快照内容以 ! 开头的是四种出错的给法。
FAKE_SOURCE = r'''
import io, os, sys
d = os.path.dirname(os.path.abspath(__file__))
c = os.path.join(d, "calls.txt")
n = int(io.open(c).read()) if os.path.exists(c) else 0
io.open(c, "w").write(str(n + 1))
snaps = sorted(f for f in os.listdir(d) if f.startswith("snap") and f.endswith(".json"))
body = io.open(os.path.join(d, snaps[min(n, len(snaps) - 1)]), encoding="utf-8").read()
if body == "!notjson":
    print("not json")
elif body == "!array":
    print("[]")
elif body == "!notok":
    print('{"ok": false, "error": "mock"}')
elif body == "!exit1":
    sys.exit(1)
else:
    sys.stdout.buffer.write(body.encode("utf-8"))
'''
FUSES_OFF = ["--idle-min", "5", "--max-min", "10", "--turn-min", "5"]      # 把别的保险丝推远，一次只测一道


def snap(state, *entries):
    return json.dumps({"ok": True, "result": {"state": state, "entries": list(entries)}}, ensure_ascii=False)


def msg(role, text):
    return {"kind": "message", "role": role, "text": text}


def sha16(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def summary(proc):
    return line_starting(proc.stdout.split("\n"), "SUMMARY ")


def calls(tmp):
    with io.open(os.path.join(tmp, "calls.txt"), encoding="utf-8") as f:
        return f.read()


def watch(tmp, snaps, *opts, out_name="out.txt", source=None):
    """写假源与快照，跑一次 watch-chat.py；返回 CompletedProcess 与输出文件文本（没写出文件就是空串）。
    out_name 给 None＝输出路径只写裸文件名（在 tmp 里跑，输出落进当前目录）。"""
    fake = os.path.join(tmp, "fake_source.py")
    with io.open(fake, "w", encoding="utf-8", newline="\n") as f:
        f.write(FAKE_SOURCE)
    for n, body in enumerate(snaps):
        with io.open(os.path.join(tmp, "snap-%03d.json" % n), "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
    if out_name is None:                       # 先判后拼：out_name 为 None 时不能先送去 os.path.join
        cwd, out = tmp, "out.txt"
    else:
        cwd, out = None, os.path.join(tmp, out_name)
    source = source or '"%s" -X utf8 -I "%s" {sid}' % (sys.executable, fake)
    proc = subprocess.run([sys.executable, "-X", "utf8", "-I", TOOL, "orca_session_id:mock-0000", out,
                           "--source-cmd", source, "--every", "0.02", *opts],
                          capture_output=True, text=True, encoding="utf-8", timeout=30, cwd=cwd)
    path = os.path.join(tmp, "out.txt")
    text = ""
    if os.path.exists(path):
        with io.open(path, encoding="utf-8") as f:
            text = f.read()
    return proc, text


class WatchChatTest(unittest.TestCase):
    def test_changed_last_assistant_text_exits_new_speech(self):
        # 条数没变、最后一条 assistant 发言的内容变了 → NEW_SPEECH
        with tempfile.TemporaryDirectory() as tmp:
            proc, out_text = watch(tmp, [snap("idle", msg("user", "请继续"), msg("assistant", "第一段发言")),
                                         snap("idle", msg("user", "请继续"), msg("assistant", "改写后的发言"))], *FUSES_OFF)
            self.assertEqual(proc.returncode, 0)      # NEW_SPEECH
            self.assertEqual(proc.stdout.split("\n")[0], "baseline fp=%s state=idle" % sha16("第一段发言"))
            self.assertTrue(summary(proc).startswith("SUMMARY reason=NEW_SPEECH elapsed="))
            self.assertTrue(out_text.startswith("REASON=NEW_SPEECH"))
            self.assertIn("  state=idle  fp=%s\n" % sha16("改写后的发言"), out_text)
            self.assertIn("【assistant】改写后的发言\n", out_text)

    def test_added_user_message_does_not_trigger(self):
        # 只多了 user 消息、最后一条 assistant 发言没变：条数变了也不触发（认内容不认条数），最后由闲置保险丝退
        with tempfile.TemporaryDirectory() as tmp:
            proc, out_text = watch(tmp, [snap("idle", msg("user", "请继续"), msg("assistant", "第一段发言")),
                                         snap("idle", msg("user", "请继续"), msg("assistant", "第一段发言"), msg("user", "又来一条"))],
                                   "--idle-min", "0.004", "--max-min", "10", "--turn-min", "5")
            self.assertEqual(proc.returncode, 1)      # IDLE
            self.assertTrue(summary(proc).startswith("SUMMARY reason=IDLE elapsed="))
            self.assertTrue(out_text.split("\n")[0].endswith("state=idle  fp=%s" % sha16("第一段发言")))

    def test_long_turn_fuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, out_text = watch(tmp, [snap("idle", msg("user", "请继续"), msg("assistant", "第一段发言")),
                                         snap("working", msg("user", "请继续"), msg("assistant", "第一段发言"), msg("assistant", "写到一半"))],
                                   "--turn-min", "0.003", "--idle-min", "5", "--max-min", "10")
            self.assertEqual(proc.returncode, 3)      # LONG_TURN
            self.assertTrue(summary(proc).startswith("SUMMARY reason=LONG_TURN elapsed="))
            self.assertIn("  state=working  fp=%s\n" % sha16("写到一半"), out_text)

    def test_max_time_fuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, out_text = watch(tmp, [snap("idle", msg("user", "请继续"), msg("assistant", "第一段发言"))],
                                   "--max-min", "0.004", "--idle-min", "5", "--turn-min", "5")
            self.assertEqual(proc.returncode, 2)      # MAX_TIME
            self.assertTrue(summary(proc).startswith("SUMMARY reason=MAX_TIME elapsed="))
            self.assertTrue(out_text.split("\n")[0].startswith("REASON=MAX_TIME"))

    def test_idle_fuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, out_text = watch(tmp, [snap("idle", msg("user", "请继续"), msg("assistant", "第一段发言"))],
                                   "--idle-min", "0.004", "--max-min", "10", "--turn-min", "5")
            self.assertEqual(proc.returncode, 1)      # IDLE
            self.assertEqual(proc.stdout.split("\n")[0], "baseline fp=%s state=idle" % sha16("第一段发言"))
            self.assertTrue(summary(proc).startswith("SUMMARY reason=IDLE elapsed="))
            self.assertTrue(out_text.split("\n")[0].startswith("REASON=IDLE"))
            self.assertTrue(out_text.split("\n")[0].endswith("state=idle  fp=%s" % sha16("第一段发言")))

    def test_read_failed_needs_six_consecutive_failures(self):
        bad, good = "!notjson", snap("idle", msg("user", "请继续"), msg("assistant", "第一段发言"))
        with tempfile.TemporaryDirectory() as tmp:
            proc, out_text = watch(tmp, [bad] * 5 + [good] + [bad] * 6)
            self.assertEqual(proc.returncode, 4)      # READ_FAILED
            self.assertTrue(summary(proc).startswith("SUMMARY reason=READ_FAILED elapsed="))
            self.assertEqual(calls(tmp), "12")   # 连续五次失败、成功一次清零、再连续六次才退
            self.assertTrue(out_text.split("\n")[0].startswith("REASON=READ_FAILED"))
            self.assertIn("state=None", out_text.split("\n")[0])

    def test_source_failures_count_as_read_failures(self):
        cases = {"输出不是合法 JSON": "!notjson", "输出是合法 JSON 但不是对象": "!array", "ok 不为真": "!notok", "退出码非 0": "!exit1"}
        for label, body in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                proc, out_text = watch(tmp, [body])
                self.assertEqual(proc.returncode, 4)  # READ_FAILED
                self.assertTrue(summary(proc).startswith("SUMMARY reason=READ_FAILED elapsed="))
                self.assertEqual(calls(tmp), "6")
                self.assertEqual(proc.stderr, "")

    def test_missing_source_program_counts_as_read_failure(self):
        # Review Focus 第 4 行
        with tempfile.TemporaryDirectory() as tmp:
            proc, out_text = watch(tmp, [], source="no-such-program-mock-0000 {sid}")
            self.assertEqual(proc.returncode, 4)      # READ_FAILED
            self.assertTrue(summary(proc).startswith("SUMMARY reason=READ_FAILED elapsed="))
            self.assertEqual(proc.stderr, "")      # 没有栈

    def test_missing_output_directory_fails_fast(self):
        # Review Focus 第 5 行
        with tempfile.TemporaryDirectory() as tmp:
            proc, _ = watch(tmp, [snap("idle", msg("assistant", "第一段发言"))], "--idle-min", "0.004", out_name="no-such-dir/out.txt")
            self.assertEqual(proc.returncode, 5)      # 用法错、开跑前检查不过：不是五类原因，不占 0–4
            self.assertIn("目录不存在", proc.stderr)
            self.assertFalse(os.path.exists(os.path.join(tmp, "calls.txt")))   # 没进轮询

    def test_no_arguments_exit_5_with_usage(self):
        # 钉住 argparse 的用法错退出码：默认是 2，改后是 5（2 已是 MAX_TIME）
        proc = subprocess.run([sys.executable, "-X", "utf8", "-I", TOOL], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(proc.returncode, 5)
        self.assertIn("usage", proc.stderr)

    def test_bare_output_file_name_is_not_a_missing_directory(self):
        # 输出路径只有文件名、没有目录部分：不查目录（当前目录就是它所在目录）
        with tempfile.TemporaryDirectory() as tmp:
            proc, out_text = watch(tmp, [snap("idle", msg("assistant", "第一段发言"))], "--idle-min", "0.004", out_name=None)
            self.assertEqual(proc.returncode, 1)      # IDLE：正常跑完，不是 5
            self.assertNotIn("目录不存在", proc.stderr)
            self.assertTrue(out_text.startswith("REASON=IDLE"))
