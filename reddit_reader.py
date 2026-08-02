#!/usr/bin/env python3
"""Read one Reddit post and its comments. Read-only, one post per invocation.

Fetches a single submission plus its comment tree through the Reddit Data API
and prints it as plain markdown. That is the whole program: there is no write
path, no crawler, no store.

Usage:
    export REDDIT_CLIENT_ID=...
    export REDDIT_CLIENT_SECRET=...
    export REDDIT_USERNAME=your_reddit_username   # for the User-Agent only

    ./reddit_reader.py https://www.reddit.com/r/ClaudeAI/comments/abc123/some_title/
    ./reddit_reader.py abc123 --limit 30
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
API_BASE = "https://oauth.reddit.com"
VERSION = "0.1.0"


class RedditError(RuntimeError):
    pass


def user_agent(username: str) -> str:
    """Identify the client, the platform, and the human behind it.

    The Responsible Builder Policy requires that we do not mask how or why we
    access Reddit data, so the operator's username is part of the string.
    """
    return f"script:seonin-reader:v{VERSION} (by /u/{username})"


def _request(url: str, *, headers: dict[str, str], data: bytes | None = None) -> dict:
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:500]
        raise RedditError(f"HTTP {e.code} from {url}\n{body}") from e
    except urllib.error.URLError as e:
        raise RedditError(f"network error contacting {url}: {e.reason}") from e


def get_token(client_id: str, client_secret: str, username: str) -> str:
    """App-only OAuth token (client_credentials). Grants read scope, nothing more."""
    creds = urllib.parse.quote(client_id) + ":" + urllib.parse.quote(client_secret)
    import base64

    basic = base64.b64encode(creds.encode()).decode()
    payload = urllib.parse.urlencode({"grant_type": "client_credentials"}).encode()
    out = _request(
        TOKEN_URL,
        headers={
            "Authorization": f"Basic {basic}",
            "User-Agent": user_agent(username),
            "Content-Type": "application/x-www-form-urlencoded",
        },
        data=payload,
    )
    token = out.get("access_token")
    if not token:
        raise RedditError(f"no access_token in response: {out}")
    return token


def parse_post_id(target: str) -> str:
    """Accept a full permalink or a bare submission id.

    Share links (/r/<sub>/s/<code>) are deliberately not handled: resolving one
    means following a redirect off the API surface. Open the link in a browser
    and pass the permalink it lands on.
    """
    target = target.strip()
    if re.fullmatch(r"[a-z0-9]{4,10}", target):
        return target
    m = re.search(r"/comments/([a-z0-9]+)", target)
    if m:
        return m.group(1)
    if re.search(r"/r/[^/]+/s/", target):
        raise RedditError(
            "share links (/s/) are not supported — open it in a browser and "
            "pass the /comments/... permalink instead"
        )
    raise RedditError(f"could not find a post id in: {target}")


def fetch_post(token: str, username: str, post_id: str, limit: int) -> tuple[dict, list[dict]]:
    url = f"{API_BASE}/comments/{post_id}?" + urllib.parse.urlencode(
        {"limit": limit, "depth": 3, "sort": "top", "raw_json": 1}
    )
    out = _request(
        url,
        headers={"Authorization": f"Bearer {token}", "User-Agent": user_agent(username)},
    )
    if not isinstance(out, list) or len(out) < 2:
        raise RedditError(f"unexpected listing shape: {str(out)[:300]}")
    post = out[0]["data"]["children"][0]["data"]
    comments = out[1]["data"]["children"]
    return post, comments


def walk(children: list[dict], depth: int = 0):
    """Yield (depth, comment) in display order, skipping 'load more' stubs."""
    for child in children:
        if child.get("kind") != "t1":
            continue
        data = child["data"]
        yield depth, data
        replies = data.get("replies")
        if isinstance(replies, dict):
            yield from walk(replies["data"]["children"], depth + 1)


def render(post: dict, comments: list[dict]) -> str:
    lines = [
        f"# {post.get('title', '(no title)')}",
        "",
        f"r/{post.get('subreddit')} · u/{post.get('author')} · "
        f"score {post.get('score')} · {post.get('num_comments')} comments",
        f"https://www.reddit.com{post.get('permalink', '')}",
        "",
    ]
    body = (post.get("selftext") or "").strip()
    if body:
        lines += [body, ""]
    elif post.get("url"):
        lines += [f"link: {post['url']}", ""]

    lines += ["---", "", "## Comments", ""]
    for depth, c in walk(comments):
        indent = "  " * depth
        text = (c.get("body") or "").strip().replace("\n", "\n" + indent + "  ")
        lines.append(f"{indent}- **u/{c.get('author')}** ({c.get('score')}): {text}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Read one Reddit post and its comments.")
    ap.add_argument("target", help="post permalink or submission id")
    ap.add_argument("--limit", type=int, default=50, help="max comments to fetch (default 50)")
    args = ap.parse_args()

    try:
        client_id = os.environ["REDDIT_CLIENT_ID"]
        client_secret = os.environ["REDDIT_CLIENT_SECRET"]
        username = os.environ["REDDIT_USERNAME"]
    except KeyError as e:
        print(f"missing environment variable: {e.args[0]}", file=sys.stderr)
        return 2

    try:
        post_id = parse_post_id(args.target)
        token = get_token(client_id, client_secret, username)
        post, comments = fetch_post(token, username, post_id, args.limit)
    except RedditError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    print(render(post, comments))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
