# 入库件（tools/）——一次性修复件，2026-12-22 用过一次、已修完：修两份验证脚本里四条「双引号内含裸反引号」的检查（shell 会把反引号当命令执行：两条报红、两条空过）——模式改为不含反引号的片段；
# 修完自检两份脚本里不再有「双引号字符串内含未转义反引号」的行（注释行除外）。会写回目标文件；目标之一 sp-t2-verify.sh 已退役，不要再对 tools/ 跑（第一处替换会断言失败）——末尾那段检查可复用。
# 用法：python -X utf8 -I retro-fix-quotes.py <verify 目录>
import io
import sys

V = sys.argv[1].replace("\\", "/")


def rd(n):
    return io.open(V + "/" + n, encoding="utf-8", newline="").read()


def rep(s, old, new, tag):
    assert s.count(old) == 1, (tag, s.count(old))
    return s.replace(old, new)


def dq_segments(line):
    """返回双引号字符串的内容列表；跳过单引号片段；反斜杠转义原样保留。"""
    segs, i, n = [], 0, len(line)
    while i < n:
        c = line[i]
        if c == "'":
            i += 1
            while i < n and line[i] != "'":
                i += 1
            i += 1
            continue
        if c == '"':
            i += 1
            buf = []
            while i < n and line[i] != '"':
                if line[i] == "\\" and i + 1 < n:
                    buf.append(line[i:i + 2])
                    i += 2
                    continue
                buf.append(line[i])
                i += 1
            i += 1
            segs.append("".join(buf))
            continue
        i += 1
    return segs


names = ("sp-s1-verify.sh", "sp-t2-verify.sh")
n = names[0]
s = rd(n)
s = rep(s, 'has "团队/接入步骤.md" "根级带 `.gitattributes`" "接入步骤 前提含 .gitattributes（回看卡二.17）"',
        'has "团队/接入步骤.md" "没有的话本机新检出（含 Orca 工人工作树）会被换成 CRLF" "接入步骤 前提含 .gitattributes（回看卡二.17）"', "s1-gitattributes")
s = rep(s, 'has "团队/接入步骤.md" "没装 `gh`" "接入步骤 已知限制含 gh 一句（回看卡二.17）"',
        'has "团队/接入步骤.md" "时，新建的 bot 首轮可能因为 Orca 的 GitHub 连接去找它" "接入步骤 已知限制含 gh 一句（回看卡二.17）"', "s1-gh")
io.open(V + "/" + n, "w", encoding="utf-8", newline="").write(s)

n = names[1]
s = rd(n)
s = rep(s, 'has "$F" "时间取 `date` 读数，不凭印象；已写的行不改" "第 10 条 时间取 date 读数、已写的行不改（回看卡二.8）"',
        'has "$F" "读数，不凭印象；已写的行不改，错了另起一行更正" "第 10 条 时间取 date 读数、已写的行不改（回看卡二.8）"', "t2-date")
s = rep(s, 'has "$F" "合并方式用 `--no-ff`（整个需求一个合并提交）" "第 27 条 合并用 --no-ff（回看卡二.6）"',
        'has "$F" "（整个需求一个合并提交），派活说明写明" "第 27 条 合并用 --no-ff（回看卡二.6）"', "t2-noff")
io.open(V + "/" + n, "w", encoding="utf-8", newline="").write(s)

total_bad = 0
for n in names:
    bad = []
    for i, l in enumerate(rd(n).split("\n"), 1):
        if l.lstrip().startswith("#"):
            continue
        for seg in dq_segments(l):
            if "`" in seg.replace("\\`", ""):
                bad.append((i, seg[:50]))
    total_bad += len(bad)
    print(n, "双引号内含未转义反引号的行数：", len(bad), bad[:6])
print("ok" if total_bad == 0 else "STILL-BAD")
