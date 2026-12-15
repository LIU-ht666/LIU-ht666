#!/usr/bin/env python3
"""Sync latest blog posts from liuleo.cn into README.md."""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

API_URL = "https://liuleo.cn/api/posts?limit=5"
BLOG_BASE_URL = "https://liuleo.cn/blog.html"
ROOT_DIR = Path(__file__).resolve().parent.parent
TARGET_FILES = [ROOT_DIR / "README.md", ROOT_DIR / "README.en.md"]

START_MARKER = "<!-- BLOG-POST-LIST:START -->"
END_MARKER = "<!-- BLOG-POST-LIST:END -->"


def fetch_posts(limit: int = 5) -> list[dict]:
    url = f"https://liuleo.cn/api/posts?limit={limit}"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "LIU-ht666-Profile-Sync/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    posts = payload.get("posts", [])
    return posts if isinstance(posts, list) else []


def format_date(iso_str: str | None) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%Y.%m.%d")
    except ValueError:
        return ""


def escape_md(text: str) -> str:
    return text.replace("[", r"\[").replace("]", r"\]").replace("\n", " ").strip()


def render_posts(posts: list[dict]) -> str:
    if not posts:
        return "- 暂无文章，前往 [liuleo.cn/blog.html](https://liuleo.cn/blog.html) 查看更多。"

    lines: list[str] = []
    for post in posts:
        slug = str(post.get("slug") or "").strip()
        title = escape_md(str(post.get("title") or "Untitled"))
        summary = escape_md(str(post.get("summary") or ""))
        date_str = format_date(post.get("publishedAt") or post.get("updatedAt"))

        if slug:
            link = f"{BLOG_BASE_URL}?post={urllib.parse.quote(slug)}"
        else:
            link = BLOG_BASE_URL

        prefix = f"`{date_str}` · " if date_str else ""
        item = f"- {prefix}[{title}]({link})"
        if summary and summary != title:
            item += f" — {summary}"
        lines.append(item)

    return "\n".join(lines)


def update_file(path: Path, rendered: str) -> bool:
    if not path.exists():
        return False
    content = path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"({re.escape(START_MARKER)})(.*?)({re.escape(END_MARKER)})",
        flags=re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError(f"Markers {START_MARKER} / {END_MARKER} not found in {path.name}")

    updated = pattern.sub(rf"\1\n{rendered}\n\3", content, count=1)
    if updated == content:
        return False

    path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    try:
        posts = fetch_posts(limit=5)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"Failed to fetch posts from {API_URL}: {exc}", file=sys.stderr)
        return 1

    rendered = render_posts(posts)
    updated_files = [p.name for p in TARGET_FILES if update_file(p, rendered)]
    if updated_files:
        print(f"Updated {', '.join(updated_files)} with {len(posts)} posts.")
    else:
        print("All README files are already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
