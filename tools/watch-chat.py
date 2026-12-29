# 只读盯场（tools/ 入库件；行为口径承主检出忽略目录里的现役脚本，五类退出原因的判定与次序、输出格式照旧）：
# 轮询 `orca agent read`，认「最后一条 assistant 发言的内容指纹」变了没有——变了且本轮已结束（state != working）
# 就退出并把新发言写进输出文件，由主会话接手；另设闲置、最长时限、长回合三道保险丝。
# 不发话、不写任何仓库；只读调度聊天。用法：
#   python -X utf8 -I watch-chat.py <orca_session_id> <输出文件> [--source-cmd CMD] [--idle-min N] [--max-min M] [--every S] [--turn-min T]
# 退出码：0=NEW_SPEECH、1=IDLE、2=MAX_TIME、3=LONG_TURN、4=READ_FAILED、5=用法错（含输出文件的目录不存在）。
import argparse
import hashlib
import io
import json
import os
import shlex
import subprocess
import sys
import time

EXIT = {"NEW_SPEECH": 0, "IDLE": 1, "MAX_TIME": 2, "LONG_TURN": 3, "READ_FAILED": 4}


class Parser(argparse.ArgumentParser):
    # argparse 用法错默认退 2，已让给 MAX_TIME，改退 5（计划口径补位第 1 条）
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(5, "%s: error: %s\n" % (self.prog, message))


def parse_source(stdout):
    # 原件 read() 里的解析一步：顶层 ok 为真时取顶层 result；解码、解析、不是对象、ok 不为真都算读取失败
    try:
        d = json.loads(stdout.decode("utf-8", errors="replace"))
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    return d.get("result") if d.get("ok") else None


def read(cmd):
    # 跑一次轮询源：命令起不来（OSError）、退出码非 0、解析不出 result，一律算一次读取失败
    try:
        r = subprocess.run(cmd, capture_output=True)
    except OSError:
        return None
    if r.returncode != 0:
        return None
    return parse_source(r.stdout)


def fp(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def last_assistant(res):
    msgs = [e for e in (res or {}).get("entries", []) if e.get("kind") == "message"]
    a = [m for m in msgs if m.get("role") == "assistant"]
    return msgs, (a[-1].get("text") if a else "")


def finish(reason, res, t0, out_path):
    msgs, text = last_assistant(res)
    L = ["REASON=%s  elapsed=%.0fs  state=%s  fp=%s" % (reason, time.time() - t0, (res or {}).get("state"), fp(text)), ""]
    tail = [m for m in msgs if m.get("role") in ("assistant", "user")][-8:]
    for m in tail:
        body = (m.get("text") or "").strip()
        L.append("【%s】%s" % (m.get("role"), body[:3000]))
        L.append("")
    with io.open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("SUMMARY reason=%s elapsed=%.0fs" % (reason, time.time() - t0))
    return EXIT[reason]


def main(argv=None):
    p = Parser()
    p.add_argument("orca_session_id")
    p.add_argument("out_path")
    p.add_argument("--source-cmd", default="orca agent read {sid} --limit 80 --json")
    p.add_argument("--idle-min", type=float, default=45)
    p.add_argument("--max-min", type=float, default=180)
    p.add_argument("--every", type=float, default=30)
    p.add_argument("--turn-min", type=float, default=25)
    a = p.parse_args(argv)
    out_dir = os.path.dirname(a.out_path)   # 目录部分为空＝裸文件名，当前目录就是它所在目录，不查
    if out_dir and not os.path.isdir(out_dir):
        sys.stderr.write("watch-chat.py: 输出文件的目录不存在：%s\n" % out_dir)
        return 5
    cmd = shlex.split(a.source_cmd.replace("{sid}", a.orca_session_id))
    idle, max_s, every, turn = a.idle_min * 60, a.max_min * 60, a.every, a.turn_min * 60
    t0 = time.time()
    base, errors, working_since = None, 0, None
    while True:
        res = read(cmd)
        if res is None:
            errors += 1
            if errors >= 6:
                return finish("READ_FAILED", None, t0, a.out_path)
            time.sleep(every)
            continue
        errors = 0
        msgs, text = last_assistant(res)
        cur = fp(text)
        if base is None:
            base = cur
            print("baseline fp=%s state=%s" % (cur, res.get("state")))
        now = time.time()
        if cur != base:
            if res.get("state") == "working":
                if working_since is None:
                    working_since = now
                if now - working_since > turn:
                    return finish("LONG_TURN", res, t0, a.out_path)
            else:
                return finish("NEW_SPEECH", res, t0, a.out_path)
        if now - t0 > max_s:
            return finish("MAX_TIME", res, t0, a.out_path)
        if now - t0 > idle:
            return finish("IDLE", res, t0, a.out_path)
        time.sleep(every)


if __name__ == "__main__":
    sys.exit(main())
