#!/usr/bin/env bash
# 检查上游仓库是否已从锚点前进。
# 退出码：0=无漂移，10=有漂移，11=检查过程出错。
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG="$ROOT/config/upstreams.json"
PYTHON="${PYTHON:-python}"

if [ ! -f "$CONFIG" ]; then
  echo "找不到配置文件：$CONFIG" >&2
  exit 11
fi

if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "找不到 Python：请设置 PYTHON 环境变量，例如 PYTHON=python3" >&2
  exit 11
fi

echo "上游漂移检查时间：$(date '+%Y-%m-%d %H:%M:%S %z')"
echo "锚点配置：$CONFIG"
echo

DRIFT=0
ERROR=0

while IFS=$'\t' read -r id repo pinned role; do
  [ -z "$id" ] && continue

  remote="$(git ls-remote "https://github.com/${repo}.git" HEAD 2>/dev/null | awk 'NR==1 {print $1}')"
  if [ -z "$remote" ]; then
    echo "[$id] $repo"
    echo "  状态: 无法获取远端 HEAD（网络或权限问题）"
    echo "  角色: $role"
    ERROR=1
    continue
  fi

  if [ "$remote" = "$pinned" ]; then
    echo "[$id] $repo"
    echo "  状态: 与锚点一致"
    echo "  锚点: $pinned"
  else
    echo "[$id] $repo"
    echo "  状态: 已漂移，需要复核移植清单"
    echo "  锚点: $pinned"
    echo "  远端: $remote"
    echo "  角色: $role"
    DRIFT=1
  fi
  echo
done < <("$PYTHON" - "$CONFIG" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as fh:
    data = json.load(fh)

for item in data["repositories"]:
    print("\t".join([
        item["id"],
        item["name"],
        item["pinned_commit"],
        item.get("role", ""),
    ]))
PY
)

echo "说明：有漂移时请复核 docs/FEATURE_GAP.md，并更新 config/upstreams.json 的锚点。"
if [ "$ERROR" -ne 0 ]; then
  exit 11
fi
if [ "$DRIFT" -ne 0 ]; then
  exit 10
fi
exit 0
