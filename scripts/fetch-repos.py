#!/usr/bin/env python3
"""拉取公开仓库数据（含最新 Release），生成 Hugo data 文件。

用法：
    GITHUB_TOKEN=xxx python3 scripts/fetch-repos.py [data/repos.json]
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

TOKEN = os.environ.get("GITHUB_TOKEN", "")
USER = os.environ.get("GITHUB_USER", "Azx8788")
OUT = sys.argv[1] if len(sys.argv) > 1 else "data/repos.json"

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "8788-blog-build",
}
if TOKEN:
    HEADERS["Authorization"] = "Bearer " + TOKEN


def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def latest_release(name, fork, archived):
    if fork or archived:
        return None
    try:
        r = get(f"https://api.github.com/repos/{USER}/{name}/releases/latest")
    except urllib.error.HTTPError:
        return None
    return {
        "tag": r.get("tag_name") or "",
        "name": r.get("name") or "",
        "published_at": (r.get("published_at") or "")[:10],
        "url": r.get("html_url") or "",
    }


def main():
    raw = get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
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
            "updated_at": r.get("updated_at") or "",
            "stargazers_count": r["stargazers_count"],
            "forks_count": r.get("forks_count", 0),
            "archived": bool(r.get("archived")),
            "fork": bool(r.get("fork")),
            "homepage": r.get("homepage") or "",
            "topics": r.get("topics") or [],
            "release": latest_release(r["name"], r.get("fork"), r.get("archived")),
        })

    repos.sort(key=lambda x: x["pushed_at"], reverse=True)

    data = {
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "repos": repos,
    }
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    released = sum(1 for r in repos if r["release"])
    print(f"wrote {OUT}: {len(repos)} repos, {released} with release")


if __name__ == "__main__":
    main()
