# tools/cost-tally.py 现行为测试（子进程黑盒；合成输入内联，五例；2027-01-01 排序用例改成判别形、审查后加两例）
# MOCK-PENDING: 本文件的合成输入全是内联造的测试夹具，不读真实数据；已登记于仓库根的登记台账
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cost-tally.py")

WINDOW_NONE = r"^# window start=none until=\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$"   # 不带旗标：start=none、until＝启动时刻


def run(*args) -> tuple[int, str, str]:
    p = subprocess.run([sys.executable, "-X", "utf8", "-I", TOOL, *args],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout.replace("\r\n", "\n"), p.stderr.replace("\r\n", "\n")


def write(path, records):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


class CostTallyTest(unittest.TestCase):
    def assistant(self, ts, mid, model, usage):
        return {"type": "assistant", "timestamp": ts,
                "message": {"id": mid, "model": model, "usage": usage}}

    def test_same_message_id_counts_once_with_the_last_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = os.path.join(tmp, "a.jsonl")
            write(a, [
                self.assistant("2026-12-27T01:00:00Z", "m1", "glm-5.3", {"input_tokens": 100, "output_tokens": 10, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 1000}),
                self.assistant("2026-12-27T01:00:05Z", "m1", "glm-5.3", {"input_tokens": 100, "output_tokens": 20, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 1000}),  # 同一 id 的后一行：只算它
                {"type": "user", "timestamp": "2026-12-27T01:00:06Z", "message": {"content": []}},                                                          # 不是 assistant：跳过
                self.assistant("2026-12-27T01:02:00Z", "m2", "glm-5.4", {"input_tokens": 50, "output_tokens": 5, "cache_creation_input_tokens": 7, "cache_read_input_tokens": 0}),
            ])
            with io.open(a, "a", encoding="utf-8", newline="\n") as f:
                f.write("不是 JSON 的一行\n")                                                                                                   # 坏行：跳过
            code, out, _ = run(a)
            lines = out.split("\n")
            self.assertEqual(code, 0)
            self.assertRegex(lines[0], WINDOW_NONE)                                                            # 首行：时间窗，不带旗标时 start=none
            self.assertEqual(lines[1].split(), ["file", "model", "resp", "input", "output", "cache_w", "cache_r", "sum", "UTC", "span"])
            self.assertEqual(lines[2].split(), ["a.jsonl", "glm-5.3", "2", "150", "25", "7", "1000", "1182", "01:00:00→01:02:00"])
            self.assertEqual(lines[3], "TOTAL files=1 responses=2 input=150 output=25 cache_w=7 cache_r=1000 sum=1182")

    def test_directory_argument_lists_each_jsonl_by_first_in_window_stamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "logs")
            os.mkdir(d)
            b, a = os.path.join(d, "b.jsonl"), os.path.join(d, "a.jsonl")
            write(b, [self.assistant("2026-12-27T02:00:00Z", "x1", "glm-5.3", {"input_tokens": 1, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 9})])
            write(a, [self.assistant("2026-12-27T03:00:00Z", "x2", "glm-5.4", {"input_tokens": 2, "output_tokens": 3, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0})])
            io.open(os.path.join(d, "c.txt"), "w").close()          # 不是 .jsonl：不收
            os.utime(a, (1700000000, 1700000000))                    # a 的记录晚、改得早；b 的记录早、改得晚：按窗内首条记录的时刻排，不按修改时间
            os.utime(b, (1700000060, 1700000060))                    # （续派会让一份记录的修改时间变新，同窗重算的行序不能跟着变——2027-01-01 场三回看发现 4）
            code, out, _ = run(d)
            lines = out.split("\n")
            self.assertEqual(code, 0)
            self.assertRegex(lines[0], WINDOW_NONE)
            self.assertEqual(lines[2].split(), ["b.jsonl", "glm-5.3", "1", "1", "1", "0", "9", "11", "02:00:00→02:00:00"])
            self.assertEqual(lines[3].split(), ["a.jsonl", "glm-5.4", "1", "2", "3", "0", "0", "5", "03:00:00→03:00:00"])
            self.assertEqual(lines[4], "TOTAL files=2 responses=2 input=3 output=4 cache_w=0 cache_r=9 sum=16")

    def test_start_and_until_bound_the_window_inclusively(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = os.path.join(tmp, "a.jsonl")
            write(a, [
                self.assistant("2026-12-27T00:30:00Z", "m0", "glm-5.3", {"input_tokens": 1, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 9}),    # 起始之前：不计
                self.assistant("2026-12-27T01:00:00Z", "m1", "glm-5.3", {"input_tokens": 10, "output_tokens": 2, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 100}),  # 恰在起始窗界：计
                self.assistant("2026-12-27T02:00:00Z", "m2", "glm-5.4", {"input_tokens": 5, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 50}),   # 恰在结束窗界：计
                self.assistant("2026-12-27T03:30:00Z", "m3", "glm-5.4", {"input_tokens": 7, "output_tokens": 7, "cache_creation_input_tokens": 7, "cache_read_input_tokens": 7}),    # 结束之后：不计
            ])
            code, out, _ = run("--start", "2026-12-27T01:00", "--until", "2026-12-27T02:00", a)
            lines = out.split("\n")
            self.assertEqual(code, 0)
            self.assertEqual(lines[0], "# window start=2026-12-27T01:00:00 until=2026-12-27T02:00:00")   # 首行逐字：不足秒的给法补足到秒后回显
            self.assertEqual(lines[2].split(), ["a.jsonl", "glm-5.3", "2", "15", "3", "0", "150", "168", "01:00:00→02:00:00"])
            self.assertEqual(lines[3], "TOTAL files=1 responses=2 input=15 output=3 cache_w=0 cache_r=150 sum=168")

    def test_post_window_only_file_is_not_listed_or_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "logs")
            os.mkdir(d)
            a, b, c = (os.path.join(d, n) for n in ("a-old.jsonl", "b-new.jsonl", "c-pre.jsonl"))
            write(a, [self.assistant("2026-12-27T01:30:00Z", "m1", "glm-5.3", {"input_tokens": 10, "output_tokens": 2, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 100})])   # 窗内
            write(b, [self.assistant("2026-12-27T03:30:00Z", "n1", "glm-5.4", {"input_tokens": 20, "output_tokens": 6, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 200})])   # 全部窗后：不列、不计 files
            write(c, [self.assistant("2026-12-27T00:30:00Z", "p1", "glm-5.3", {"input_tokens": 1, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 9})])      # 全部窗前：照旧列出（勿扩）
            code, out, _ = run("--start", "2026-12-27T01:00", "--until", "2026-12-27T02:00", d)
            lines = out.split("\n")
            self.assertEqual(code, 0)
            self.assertEqual(lines[0], "# window start=2026-12-27T01:00:00 until=2026-12-27T02:00:00")
            rows = [ln for ln in lines if ln.startswith(("a-old", "b-new", "c-pre"))]
            self.assertEqual([r.split()[0] for r in rows], ["c-pre.js", "a-old.js"])      # b-new 不列；c-pre 照列（窗内无记录的排最前，其后按窗内首条记录的时刻）
            self.assertEqual(lines[4], "TOTAL files=2 responses=1 input=10 output=2 cache_w=0 cache_r=100 sum=112")       # b-new 不计入 TOTAL
            self.assertFalse([ln for ln in lines if ln.startswith("b-new")])

    def test_invalid_start_or_until_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = os.path.join(tmp, "a.jsonl")
            write(a, [self.assistant("2026-12-27T01:00:00Z", "m1", "glm-5.3", {"input_tokens": 10, "output_tokens": 2, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 100})])
            code, out, err = run("--start", "2026-13-01T00:00:00", a)                     # 月份数值非法：退 2、可读报错、无栈
            self.assertEqual(code, 2)
            self.assertEqual(out, "")
            self.assertIn("--start", err)
            self.assertIn("UTC ISO", err)
            self.assertNotIn("Traceback", err)
            code, _, err = run("--until", "2026-02-30T00:00:00", a)                       # 日期数值非法：同样退 2
            self.assertEqual(code, 2)
            self.assertIn("--until", err)
            self.assertNotIn("Traceback", err)

    # ---- 2027-01-01 回看批独立审查后的修复（审查报告 Minor 1、2）----

    def test_rows_with_the_same_first_stamp_sort_by_full_file_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "logs")
            os.mkdir(d)
            x1, x2 = os.path.join(d, "worker-x1.jsonl"), os.path.join(d, "worker-x2.jsonl")
            write(x1, [self.assistant("2026-12-27T02:00:00Z", "m1", "glm-5.3", {"input_tokens": 1, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0})])
            write(x2, [self.assistant("2026-12-27T02:00:00Z", "m2", "glm-5.3", {"input_tokens": 2, "output_tokens": 3, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0})])
            os.utime(x2, (1700000000, 1700000000))                    # 两文件窗内首条同刻、显示名同是 worker-x（前 8 字符）：行序按完整文件名，x1 在前，不跟修改时间走
            os.utime(x1, (1700000060, 1700000060))
            code, out, _ = run(d)
            lines = out.split("\n")
            self.assertEqual(code, 0)
            self.assertEqual([ln.split()[7] for ln in lines[2:4]], ["2", "5"])      # 两行的 sum 列：x1＝2、x2＝5

    def test_directory_and_its_own_file_passed_together_count_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "logs")
            os.mkdir(d)
            a = os.path.join(d, "a.jsonl")
            write(a, [self.assistant("2026-12-27T01:00:00Z", "m1", "glm-5.3", {"input_tokens": 10, "output_tokens": 2, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 100})])
            code, out, _ = run(d, a)                                  # 目录与它里面的单个文件同时给：只算一份
            lines = out.split("\n")
            self.assertEqual(code, 0)
            self.assertEqual(lines[3], "TOTAL files=1 responses=1 input=10 output=2 cache_w=0 cache_r=100 sum=112")
