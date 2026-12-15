"""Herencia status board: a local web page in four columns, live from GitHub.

Reads status/board.json from the engine repo's main branch, checks every PR the
cards name, and adds PRs merged in the last 7 days. A card whose PRs have all
merged moves to Done by itself. The page re-checks every 60 seconds.

Run:  python tools/board/server.py            (http://127.0.0.1:8765)
      python tools/board/server.py --lan      (also reachable from a phone on the same Wi-Fi)
      python tools/board/server.py --local    (read status/board.json from this checkout)
Token: environment variable HERENCIA_GH_TOKEN (read access to both repos).
Standard library only.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import socket
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

OWNER = "bikeboy480-commits"
REPOS = {"engine": "Herencia", "content": "herencia-content"}
LABEL = {"engine": "Engine", "content": "Content"}
BOARD_PATH = "status/board.json"
HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
CACHE_SECONDS = 60
DONE_DAYS = 7
DONE_MAX = 12


def pr_url(repo: str, number: int) -> str:
    return f"https://github.com/{OWNER}/{REPOS[repo]}/pull/{number}"


def pr_label(repo: str, number: int) -> str:
    return f"{LABEL[repo]} PR {number}"


def assemble(board: dict, states: dict, merged_recent: list, today: dt.date) -> dict:
    """Pure: build the page model.

    states: {(repo, n): {"state": "open"|"closed", "merged_at": iso|None}}
    merged_recent: [{"repo", "n", "title", "merged_at"}]
    """
    cutoff = today - dt.timedelta(days=DONE_DAYS)
    named = set()
    out_cols = []
    moved = []
    for col in board.get("columns", []):
        cards = []
        for card in col.get("cards", []):
            c = dict(card)
            prs = [(r, int(n)) for r, n in c.get("prs", [])]
            named.update(prs)
            links = [[pr_label(r, n), pr_url(r, n)] for r, n in prs] + list(c.get("links", []))
            c["links"] = links
            st = [states.get(p) for p in prs]
            if col.get("key") != "done" and prs and all(s and s.get("merged_at") for s in st):
                c["date"] = max(s["merged_at"] for s in st)[:10]
                c["auto"] = "merged"
                c.pop("pick", None)
                c.pop("need", None)
                moved.append(c)
                continue
            if any(s and s.get("state") == "closed" and not s.get("merged_at") for s in st):
                c["flag"] = "A PR here was closed without merging"
            cards.append(c)
        out_cols.append({**{k: v for k, v in col.items() if k != "cards"}, "cards": cards})

    done = next((c for c in out_cols if c.get("key") == "done"), None)
    if done is None:
        done = {"key": "done", "title": "Done lately", "sub": f"last {DONE_DAYS} days", "cards": []}
        out_cols.append(done)
    extra = []
    for m in merged_recent:
        if (m["repo"], m["n"]) in named:
            continue
        extra.append({
            "tag": LABEL[m["repo"]], "title": m["title"], "date": m["merged_at"][:10], "auto": "merged",
            "links": [[pr_label(m["repo"], m["n"]), pr_url(m["repo"], m["n"])]],
        })
    all_done = moved + done["cards"] + extra

    def recent(c):
        d = c.get("date")
        if not d:
            return True
        try:
            return dt.date.fromisoformat(d[:10]) >= cutoff
        except ValueError:
            return True

    all_done = [c for c in all_done if recent(c)]
    all_done.sort(key=lambda c: c.get("date") or "", reverse=True)
    done["cards"] = all_done[:DONE_MAX]
    return {"updated": board.get("updated", ""), "columns": out_cols}


class GitHub:
    def __init__(self, token: str | None):
        self.token = token
        self._cache: dict = {}
        self._lock = threading.Lock()

    def get(self, path: str):
        now = time.time()
        with self._lock:
            hit = self._cache.get(path)
            if hit and now - hit[0] < CACHE_SECONDS:
                return hit[1]
        req = urllib.request.Request("https://api.github.com/" + path, headers={
            "Accept": "application/vnd.github+json", "User-Agent": "herencia-board"})
        if self.token:
            req.add_header("Authorization", "Bearer " + self.token)
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
        with self._lock:
            self._cache[path] = (now, data)
        return data

    def board(self) -> dict:
        data = self.get(f"repos/{OWNER}/{REPOS['engine']}/contents/{BOARD_PATH}?ref=main")
        return json.loads(base64.b64decode(data["content"]).decode("utf-8"))

    def pr(self, repo: str, n: int) -> dict:
        d = self.get(f"repos/{OWNER}/{REPOS[repo]}/pulls/{n}")
        return {"state": d["state"], "merged_at": d.get("merged_at")}

    def merged_recent(self, today: dt.date) -> list:
        cutoff = (today - dt.timedelta(days=DONE_DAYS)).isoformat()
        out = []
        for repo, name in REPOS.items():
            rows = self.get(f"repos/{OWNER}/{name}/pulls?state=closed&sort=updated&direction=desc&per_page=50")
            for p in rows:
                if p.get("merged_at") and p["merged_at"][:10] >= cutoff:
                    out.append({"repo": repo, "n": p["number"], "title": p["title"], "merged_at": p["merged_at"]})
        return out


def build(gh: GitHub, local: bool) -> dict:
    today = dt.date.today()
    if local:
        board = json.loads((REPO_ROOT / BOARD_PATH).read_text(encoding="utf-8"))
    else:
        board = gh.board()
    wanted = {(r, int(n)) for col in board.get("columns", []) for c in col.get("cards", []) for r, n in c.get("prs", [])}
    states = {}
    for r, n in wanted:
        try:
            states[(r, n)] = gh.pr(r, n)
        except Exception:
            pass
    model = assemble(board, states, gh.merged_recent(today), today)
    model["checked"] = dt.datetime.now().strftime("%I:%M %p").lstrip("0")
    return model


def make_handler(gh: GitHub, local: bool):
    page = (HERE / "board.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, page, "text/html; charset=utf-8")
            elif self.path == "/api/board":
                try:
                    body = json.dumps(build(gh, local)).encode("utf-8")
                    self._send(200, body, "application/json")
                except urllib.error.HTTPError as e:
                    msg = f"GitHub said {e.code}. Is HERENCIA_GH_TOKEN set and still valid?"
                    self._send(502, json.dumps({"error": msg}).encode(), "application/json")
                except Exception as e:  # network down, bad JSON
                    self._send(502, json.dumps({"error": f"{type(e).__name__}: {e}"}).encode(), "application/json")
            else:
                self._send(404, b"not found", "text/plain")

        def log_message(self, *args):
            pass

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--lan", action="store_true", help="listen on the local network too (phone on same Wi-Fi)")
    ap.add_argument("--local", action="store_true", help="read status/board.json from this checkout, not GitHub")
    a = ap.parse_args()
    token = os.environ.get("HERENCIA_GH_TOKEN")
    if not token:
        print("Warning: HERENCIA_GH_TOKEN is not set. The repos are private, so GitHub will refuse.")
    host = "0.0.0.0" if a.lan else "127.0.0.1"
    srv = ThreadingHTTPServer((host, a.port), make_handler(GitHub(token), a.local))
    print(f"Herencia board: http://127.0.0.1:{a.port}")
    if a.lan:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            print(f"On your phone (same Wi-Fi): http://{s.getsockname()[0]}:{a.port}")
            s.close()
        except OSError:
            pass
    srv.serve_forever()


if __name__ == "__main__":
    main()
