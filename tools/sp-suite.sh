#!/usr/bin/env bash
# 团队/ 的现行验证套件运行器（入库件，2026-12-27 起在 tools/；2026-12-26 条文分层批起，接替 run2retro-suite.sh）。
# 每份脚本全量重定向落档（输出目录 suite-<标签>-<名字>.log），只打退出码、报错行数与汇总行。
# 用法：bash sp-suite.sh <仓库根> <标签> [家目录或其副本]
#   第三个参数给了，就加一轮装机脚本的 verify（该目录必须已装过与 <仓库根> 源头一致的件；只拷未装的旧家目录会红）。
#   传给各脚本的目录一律用绝对路径——有的脚本会先切到仓库根，相对路径会指错。
#   输出目录（日志、打包目录、装机边界测试的临时家目录）默认落 <仓库根>/.superpowers/sdd/tools-out/（git 忽略），
#   不落在脚本旁边——脚本已入库，落在旁边会弄脏工作区；要换位置设环境变量 OUT_DIR。
set -u
ROOT="${1:?repo root}"
TAG="${2:?tag}"
HOME_DIR="${3:-}"
HERE="$(cd "$(dirname "$0")" && pwd)"
WTV="$HERE"
OUT="${OUT_DIR:-$ROOT/.superpowers/sdd/tools-out}"
mkdir -p "$OUT"
LIB="E:/AIProject/vibe-methods"
BASE_LAYERING="${BASE_LAYERING:-900897e}"   # 铁律钉值所据的提交（2026-12-29 场一回看批 900897e：铁律 3 加一句并取短写法后重钉；此前＝条文分层批的基点 486261f）
run() {
  local name="$1"; shift
  local log="$OUT/suite-$TAG-$name.log"
  "$@" > "$log" 2>&1; local code=$?
  local sum errs
  sum=$(grep -E "^SUMMARY" "$log" | tail -1)
  errs=$(grep -ciE 'no such file|not found|syntax error|unbound variable|Traceback' "$log")
  printf '%-10s exit=%s 报错行=%s %s\n' "$name" "$code" "$errs" "$sum"
  grep -E "^FAIL" "$log" | head -14 | sed 's/^/      /'
}
run fullaccess bash "$WTV/sp-fullaccess-verify.sh" "$ROOT" db8441a "$LIB"
run s3retro    bash "$WTV/sp-s3retro-verify.sh" "$ROOT" "$WTV"
run s1         bash "$WTV/sp-s1-verify.sh" "$ROOT" b8bb67e
run flowcut    bash "$WTV/sp-flowcut-verify.sh" "$ROOT" 39a7487 "$WTV"
run layering   bash "$WTV/sp-layering-verify.sh" "$ROOT" "$BASE_LAYERING"
run pack       python -X utf8 -I "$WTV/sp-bot-pack.py" stage "$ROOT" "$OUT/suite-$TAG-stage"
run packtests  python -X utf8 -I "$WTV/fullaccess-pack-tests.py" "$ROOT" "$OUT"
run readme     python -X utf8 -I "$WTV/readme-verify.py" "$ROOT"
run unittests python -X utf8 -I -B -m unittest discover -s "$ROOT/tools/tests" -p "test_*.py"
if [ -n "$HOME_DIR" ]; then
  run home     python -X utf8 -I "$WTV/sp-bot-pack.py" verify "$ROOT" "$HOME_DIR"
fi
