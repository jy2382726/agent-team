# tools/send-log.py 测试（子进程黑盒；合成台词内联、临时文件走 tempfile 自清，七例）
# MOCK-PENDING: 本文件的合成输入全是内联造的测试夹具，不读真实数据；已登记于仓库根的登记台账
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "send-log.py")


def run(*args) -> tuple[int, str, str]:
    p = subprocess.run([sys.executable, "-X", "utf8", "-I", TOOL, *args],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout.replace("\r\n", "\n"), p.stderr.replace("\r\n", "\n")


TEXT = "第一行\n第二行"
SHA = hashlib.sha256(TEXT.encode("utf-8")).hexdigest()      # 64 位全文指纹


def speech(tmp, name, text, newline="\n"):
    path = os.path.join(tmp, name)
    with io.open(path, "w", encoding="utf-8", newline=newline) as f:
        f.write(text)
    return path


def log_lines(log):
    with io.open(log, encoding="utf-8") as f:
        return [l for l in f.read().split("\n") if l]


class SendLogTest(unittest.TestCase):
    def test_three_states_record_receipt_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            log, talk = os.path.join(tmp, "log.jsonl"), speech(tmp, "talk.txt", TEXT)
            code, out, _ = run("check", "--log", log, talk)                       # 台账还没有：无记录
            self.assertEqual((code, out), (1, "none fp=%s\n" % SHA[:16]))
            code, out, _ = run("record", "--log", log, "--chat", "agent-team-调度", talk)
            self.assertEqual(code, 0)
            self.assertTrue(out.startswith("record fp=%s chat=agent-team-调度 time=" % SHA[:16]))
            rec = json.loads(log_lines(log)[0])
            self.assertEqual((rec["kind"], rec["chat"], rec["file"], rec["sha256"]), ("record", "agent-team-调度", talk, SHA))
            self.assertRegex(rec["time"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
            code, out, _ = run("check", "--log", log, talk)                       # 记了、还没补回执
            self.assertEqual(code, 2)
            self.assertTrue(out.startswith("unconfirmed fp=%s record=%s\n" % (SHA[:16], rec["time"])))
            code, out, _ = run("receipt", "--log", log, talk)
            self.assertEqual(code, 0)
            self.assertTrue(out.startswith("receipt fp=%s time=" % SHA[:16]))
            rows = [json.loads(l) for l in log_lines(log)]
            self.assertEqual(rows[0], rec)                                         # 只追加：旧行原样
            self.assertEqual((rows[1]["kind"], rows[1]["sha256"]), ("receipt", SHA))
            code, out, _ = run("check", "--log", log, talk)                       # 有回执：发过
            self.assertEqual((code, out), (0, "sent fp=%s record=%s receipt=%s\n" % (SHA[:16], rec["time"], rows[1]["time"])))

    def test_check_follows_the_latest_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            log, talk = os.path.join(tmp, "log.jsonl"), speech(tmp, "talk.txt", TEXT)

            def rec(time):                        # 手写台账行，时间取定值
                return {"kind": "record", "time": time, "chat": "c", "file": talk, "sha256": SHA}

            def rcp(time):
                return {"kind": "receipt", "time": time, "sha256": SHA}

            def ledger(*rows):
                with io.open(log, "w", encoding="utf-8", newline="\n") as f:
                    f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))

            ledger(rec("2026-12-30T01:00:00Z"), rcp("2026-12-30T01:01:00Z"), rec("2026-12-30T02:00:00Z"))   # 同一台词再记一次（比如重发），还没有回执
            code, out, _ = run("check", "--log", log, talk)
            self.assertEqual((code, out), (2, "unconfirmed fp=%s record=2026-12-30T02:00:00Z\n" % SHA[:16]))  # 按最新一条 record 判，不沿用上一次的回执
            ledger(rec("2026-12-30T01:00:00Z"), rcp("2026-12-30T01:01:00Z"), rec("2026-12-30T02:00:00Z"), rcp("2026-12-30T02:05:00Z"))
            run("receipt", "--log", log, talk)                                     # 首条回执之后再补一次回执
            self.assertEqual(len(log_lines(log)), 5)                               # 每调用一次追加一行
            code, out, _ = run("check", "--log", log, talk)
            self.assertEqual((code, out), (0, "sent fp=%s record=2026-12-30T02:00:00Z receipt=2026-12-30T02:05:00Z\n" % SHA[:16]))  # 结论不变，取首条回执的时间

    def test_check_matches_by_content_not_by_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, "log.jsonl")
            a = speech(tmp, "a.txt", TEXT)                                         # LF
            c = speech(tmp, "c.txt", TEXT, newline="\r\n")                          # 同样的话、CRLF 行尾、另一个文件名
            run("record", "--log", log, "--chat", "c", a)
            code, out, _ = run("check", "--log", log, c)                            # 按内容认：行尾与文件名不同也算同一条
            self.assertEqual(code, 2)
            self.assertIn("fp=%s" % SHA[:16], out)
            code, out, _ = run("check", "--log", log, "--sha256", SHA)             # 不给文件、直接给指纹，结论相同
            self.assertEqual(code, 2)
            with io.open(a, "a", encoding="utf-8", newline="\n") as f:
                f.write("\n补一句")                                                  # 台词改了：是另一条
            code, out, _ = run("check", "--log", log, a)
            self.assertEqual(code, 1)

    def test_usage_error_exits_3_not_2(self):
        # Review Focus 第 1 行
        with tempfile.TemporaryDirectory() as tmp:
            log, talk = os.path.join(tmp, "log.jsonl"), speech(tmp, "talk.txt", TEXT)
            cases = [["check", talk],                                 # 缺 --log
                     ["check", "--log", log],                         # 台词文件与 --sha256 都没给
                     ["check", "--log", log, talk, "--sha256", SHA],  # 都给了
                     ["check", "--log", log, "--sha256", "abc"],      # 不是 64 位十六进制
                     ["check", "--log", log, ""],                     # 台词文件给了空串
                     ["record", "--log", log, talk],                  # record 缺 --chat
                     ["send", "--log", log, talk]]                    # 没有这个子命令
            for args in cases:
                with self.subTest(" ".join(args[:2])):
                    code, out, _ = run(*args)
                    self.assertEqual(code, 3)                         # 2 是「记了未确认发」，不能被用法错占用
                    self.assertEqual(out, "")

    def test_corrupt_ledger_line_is_an_error_not_none(self):
        # Review Focus 第 2 行
        with tempfile.TemporaryDirectory() as tmp:
            log, talk = os.path.join(tmp, "log.jsonl"), speech(tmp, "talk.txt", TEXT)
            run("record", "--log", log, "--chat", "c", talk)
            with io.open(log, "a", encoding="utf-8", newline="\n") as f:
                f.write("不是 JSON 的一行\n")
            code, out, err = run("check", "--log", log, talk)
            self.assertEqual((code, out), (3, ""))                    # 不当成「没有这条」
            self.assertIn("第 2 行", err)

    def test_receipt_without_record_is_rejected(self):
        # Review Focus 第 3 行
        with tempfile.TemporaryDirectory() as tmp:
            log, talk = os.path.join(tmp, "log.jsonl"), speech(tmp, "talk.txt", TEXT)
            code, out, _ = run("receipt", "--log", log, talk)        # 没 record 就补回执：次序乱了
            self.assertEqual((code, out), (3, ""))
            self.assertFalse(os.path.exists(log))                     # 台账不追加

    def test_record_rejects_unreadable_speech_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            log, bad = os.path.join(tmp, "log.jsonl"), os.path.join(tmp, "bad.txt")
            with io.open(bad, "wb") as f:
                f.write(b"\xff\xfe\x00 not utf-8")
            for path in (os.path.join(tmp, "missing.txt"), bad):
                with self.subTest(os.path.basename(path)):
                    code, out, _ = run("record", "--log", log, "--chat", "c", path)
                    self.assertEqual((code, out), (3, ""))
                    self.assertFalse(os.path.exists(log))             # 不记一条算不出指纹的 record
