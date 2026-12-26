#!/usr/bin/env bash
# 拉取公开仓库数据，生成 Hugo data 文件
# 用法：GITHUB_TOKEN=xxx ./scripts/fetch-repos.sh [输出路径]
set -euo pipefail

out="${1:-data/repos.json}"
user="${GITHUB_USER:-Azx8788}"
token="${GITHUB_TOKEN:-}"

mkdir -p "$(dirname "$out")"

if [ -n "$token" ]; then
  curl -fsSL \
    -H "Authorization: Bearer $token" \
    -H "Accept: application/vnd.github+json" \
    "https://api.github.com/users/$user/repos?per_page=100&sort=pushed" \
    -o /tmp/repos-raw.json
else
  curl -fsSL -H "Accept: application/vnd.github+json" \
    "https://api.github.com/users/$user/repos?per_page=100&sort=pushed" \
    -o /tmp/repos-raw.json
fi

python3 - "$out" <<'PY'
import json, sys, datetime

out = sys.argv[1]
raw = json.load(open("/tmp/repos-raw.json"))
if isinstance(raw, dict):
    raise SystemExit("GitHub API error: " + str(raw.get("message")))

repos = []
for r in raw:
    if r.get("private"):
        continue
    repos.append({
        "name": r["name"],
        "html_url": r["html_url"],
        "description": (r.get("description") or "").strip(),
        "language": r.get("language") or "",
        "pushed_at": r["pushed_at"],
        "stargazers_count": r["stargazers_count"],
        "forks_count": r["forks_count"],
        "archived": bool(r.get("archived")),
        "fork": bool(r.get("fork")),
        "homepage": r.get("homepage") or "",
        "topics": r.get("topics") or [],
    })

repos.sort(key=lambda x: x["pushed_at"], reverse=True)

data = {
    "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "repos": repos,
}
json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"wrote {out}: {len(repos)} repos")
PY
