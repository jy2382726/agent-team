# tools/cost-tally.py 现行为测试（子进程黑盒；合成输入内联，两例）
# MOCK-PENDING: 本文件的合成输入全是内联造的测试夹具，不读真实数据；已登记于仓库根的登记台账
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cost-tally.py")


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
            self.assertEqual(lines[0].split(), ["file", "model", "resp", "input", "output", "cache_w", "cache_r", "sum", "UTC", "span"])
            self.assertEqual(lines[1].split(), ["a.jsonl", "glm-5.3", "2", "150", "25", "7", "1000", "1182", "01:00:00→01:02:00"])
            self.assertEqual(lines[2], "TOTAL files=1 responses=2 input=150 output=25 cache_w=7 cache_r=1000 sum=1182")

    def test_directory_argument_lists_each_jsonl_by_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "logs")
            os.mkdir(d)
            b, a = os.path.join(d, "b.jsonl"), os.path.join(d, "a.jsonl")
            write(b, [self.assistant("2026-12-27T02:00:00Z", "x1", "glm-5.3", {"input_tokens": 1, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 9})])
            write(a, [self.assistant("2026-12-27T03:00:00Z", "x2", "glm-5.4", {"input_tokens": 2, "output_tokens": 3, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0})])
            io.open(os.path.join(d, "c.txt"), "w").close()          # 不是 .jsonl：不收
            os.utime(b, (1700000000, 1700000000))                    # b 改得早、a 改得晚：按修改时间排，不按文件名
            os.utime(a, (1700000060, 1700000060))
            code, out, _ = run(d)
            lines = out.split("\n")
            self.assertEqual(code, 0)
            self.assertEqual(lines[1].split(), ["b.jsonl", "glm-5.3", "1", "1", "1", "0", "9", "11", "02:00:00→02:00:00"])
            self.assertEqual(lines[2].split(), ["a.jsonl", "glm-5.4", "1", "2", "3", "0", "0", "5", "03:00:00→03:00:00"])
            self.assertEqual(lines[3], "TOTAL files=2 responses=2 input=3 output=4 cache_w=0 cache_r=9 sum=16")
