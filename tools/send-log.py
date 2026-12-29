# 代发台账（入库件，2026-12-30 起）：替库主往聊天里发台词时留账，口径是「先记后发」——发出之前先 record，发完再 receipt；
#   中途中断后用 check 核对某条台词发没发过，凭退出码分三态，才分得清哪条发没发过。本工具不发话，只往 --log 指定的台账追加行。用法：
#   python -X utf8 -I send-log.py record  --log <台账.jsonl> --chat <聊天> <台词文件>
#   python -X utf8 -I send-log.py receipt --log <台账.jsonl> (<台词文件> | --sha256 <64 位>)
#   python -X utf8 -I send-log.py check   --log <台账.jsonl> (<台词文件> | --sha256 <64 位>)
#   台账：UTF-8、LF、一行一个 JSON 对象、只追加（文件不存在就建；末尾是半行时先补一个换行再追加）。台词指纹＝文件按 UTF-8 读入（去 BOM、行尾统一成 LF）后
#   全文的 sha256：台账存 64 位全文值，stdout 显示前 16 位；按内容认，不按路径认。
# 退出码：record 与 receipt 记上＝0；check：0=发过（有回执）、1=无记录、2=记了未确认发（有 record 没 receipt）；
#   3=出错（用法错、台词文件读不到或不是 UTF-8、台账读不懂或有损坏行、没 record 就补回执）。用法错退 3 不退 argparse
#   默认的 2——2 已让给「记了未确认发」。
import argparse
import hashlib
import io
import json
import os
import re
import sys
import time

EXIT = {"none": 1, "unconfirmed": 2, "error": 3}
UTC = "%Y-%m-%dT%H:%M:%SZ"


class LedgerError(Exception):
    """台账读不懂（不是 UTF-8、有损坏行），或不让他做这件事（没 record 就补回执）。
    一律报给调用方、退出 3——损坏行不当成「没有这条」，否则会重发。"""


class Parser(argparse.ArgumentParser):
    # argparse 用法错默认退 2，已让给「记了未确认发」，改退 3
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(EXIT["error"], "%s: error: %s\n" % (self.prog, message))


def speech_sha256(path):
    # utf-8-sig 去掉开头的 BOM；文本模式读入时行尾统一成 LF。读不到、不是 UTF-8 都抛给 main 转成退出 3
    with io.open(path, encoding="utf-8-sig") as f:
        text = f.read()
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def lookup(log_path, sha):
    # 只读台账，返回「该指纹最新一条 record 的时间、其后首条 receipt 的时间」，没有就是 None
    if not os.path.exists(log_path):
        return None, None
    try:
        with io.open(log_path, encoding="utf-8") as f:
            lines = f.read().split("\n")
    except UnicodeDecodeError:
        raise LedgerError("台账里有不是 UTF-8 的字节，读不懂：%s" % log_path)
    record_time = receipt_time = None
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            row = None
        shape_ok = isinstance(row, dict) and row.get("kind") in ("record", "receipt")
        need = ("kind", "time", "sha256") + (("chat",) if shape_ok and row["kind"] == "record" else ())
        if not shape_ok or any(not isinstance(row.get(k), str) for k in need):
            raise LedgerError("台账第 %d 行损坏（不是 JSON 对象，或 kind／time／sha256 缺失、不是字符串——kind 只有 record 与 "
                              "receipt，record 还要带 chat）：%s" % (n, line.strip()[:40]))
        if row["sha256"].lower() != sha:
            continue
        if row["kind"] == "record":
            record_time, receipt_time = row["time"], None
        elif record_time is not None and receipt_time is None:
            receipt_time = row["time"]
    return record_time, receipt_time


def append(log_path, entry):
    # 只追加：一行一个 JSON 对象，UTF-8、LF；文件不存在就建。
    # 台账已有内容而末字节不是换行（上一次写到一半就断了）：先补一个换行——不然新行接在半行后面，连自己也读不回
    half_line = False
    if os.path.isfile(log_path) and os.path.getsize(log_path) > 0:
        with io.open(log_path, "rb") as f:
            f.seek(-1, os.SEEK_END)
            half_line = f.read(1) != b"\n"
    with io.open(log_path, "a", encoding="utf-8", newline="\n") as f:
        if half_line:
            f.write("\n")
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main(argv=None):
    p = Parser()
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("--log", required=True)
    r.add_argument("--chat", required=True)
    r.add_argument("speech")
    subs = {name: sub.add_parser(name) for name in ("receipt", "check")}
    for s in subs.values():
        s.add_argument("--log", required=True)
        s.add_argument("--sha256", help="台词的 64 位全文指纹，大小写不敏感；代替台词文件")
        s.add_argument("speech", nargs="?", help="台词文件；与 --sha256 二选一")
    a = p.parse_args(argv)
    if a.cmd != "record":
        if a.sha256 is not None and not re.fullmatch(r"[0-9a-fA-F]{64}", a.sha256):
            subs[a.cmd].error("--sha256 要 64 位十六进制，实得 %r" % a.sha256)
        if (a.speech is None) == (a.sha256 is None):
            subs[a.cmd].error("台词文件与 --sha256 二选一：都给或都不给都是用法错")
    try:
        if a.cmd == "record":
            sha = speech_sha256(a.speech)
            t = time.strftime(UTC, time.gmtime())
            append(a.log, {"kind": "record", "time": t, "chat": a.chat, "file": a.speech, "sha256": sha})
            print("record fp=%s chat=%s time=%s" % (sha[:16], a.chat, t))
            return 0
        # 判 None 不判真假值：台词文件给了空串也是「给了」，落到打开文件失败退 3——不然会去 .lower() 一个 None、带栈退 1，与「无记录」撞码
        sha = speech_sha256(a.speech) if a.speech is not None else a.sha256.lower()
        record_time, receipt_time = lookup(a.log, sha)
        if a.cmd == "receipt":
            if record_time is None:
                raise LedgerError("台账里没有这条台词的 record，不能先补回执（先 record 再 receipt）：%s" % a.log)
            t = time.strftime(UTC, time.gmtime())
            append(a.log, {"kind": "receipt", "time": t, "sha256": sha})
            print("receipt fp=%s time=%s" % (sha[:16], t))
            return 0
        if record_time is None:
            print("none fp=%s" % sha[:16])
            return EXIT["none"]
        if receipt_time is None:
            print("unconfirmed fp=%s record=%s" % (sha[:16], record_time))
            return EXIT["unconfirmed"]
        print("sent fp=%s record=%s receipt=%s" % (sha[:16], record_time, receipt_time))
        return 0
    except (LedgerError, OSError) as e:
        sys.stderr.write("send-log.py: %s\n" % e)
        return EXIT["error"]
    except UnicodeDecodeError:
        # 只会来自台词文件：台账的解码错误在 lookup 里已经转成 LedgerError
        sys.stderr.write("send-log.py: 台词文件不是 UTF-8：%s\n" % a.speech)
        return EXIT["error"]


if __name__ == "__main__":
    sys.exit(main())
