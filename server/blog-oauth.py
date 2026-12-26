#!/usr/bin/env python3
"""博客 OAuth 中转服务（只监听 127.0.0.1，由 nginx 反代 /oauth/）。

职责：持有 client_secret，替浏览器完成 code -> token 交换与 refresh。
不存任何 token，不留日志里的凭据。
"""
import json
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CONF = os.environ.get("BLOG_OAUTH_CONF", "/root/.config/blog-oauth.env")
ORIGIN = os.environ.get("BLOG_OAUTH_ORIGIN", "https://blog.mxy8788.cc.cd")
PORT = int(os.environ.get("BLOG_OAUTH_PORT", "8790"))

TOKEN_URL = "https://github.com/login/oauth/access_token"


def load_conf():
    conf = {}
    try:
        with open(CONF, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                conf[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return conf


def github_token(payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        TOKEN_URL,
        data=data,
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        return {"error": "http_%s" % err.code, "error_description": err.read().decode("utf-8", "ignore")[:300]}


class Handler(BaseHTTPRequestHandler):
    server_version = "blog-oauth/1.0"

    def log_message(self, fmt, *args):  # 只记路径，不记 body
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def cors(self):
        self.send_header("Access-Control-Allow-Origin", ORIGIN)
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")

    def reply(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.cors()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if self.path.rstrip("/") == "/oauth/health":
            conf = load_conf()
            done = bool(conf.get("GITHUB_CLIENT_ID")) and bool(conf.get("GITHUB_CLIENT_SECRET"))
            self.reply(200, {"ok": True, "configured": done, "origin": ORIGIN})
            return
        self.reply(404, {"error": "not_found"})

    def do_POST(self):
        path = self.path.split("?")[0].rstrip("/")
        if path not in ("/oauth/exchange", "/oauth/refresh"):
            self.reply(404, {"error": "not_found"})
            return

        conf = load_conf()
        client_id = conf.get("GITHUB_CLIENT_ID", "")
        client_secret = conf.get("GITHUB_CLIENT_SECRET", "")
        if not client_id or not client_secret:
            self.reply(503, {"error": "not_configured",
                             "error_description": "服务器尚未配置 GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 8192:
                raise ValueError("bad length")
            body = json.loads(self.rfile.read(length).decode())
        except Exception:
            self.reply(400, {"error": "bad_request"})
            return

        if path == "/oauth/exchange":
            code = str(body.get("code") or "")
            if not code:
                self.reply(400, {"error": "missing_code"})
                return
            payload = {
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
            }
            if body.get("redirect_uri"):
                payload["redirect_uri"] = str(body["redirect_uri"])
        else:
            rt = str(body.get("refresh_token") or "")
            if not rt:
                self.reply(400, {"error": "missing_refresh_token"})
                return
            payload = {
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "refresh_token",
                "refresh_token": rt,
            }

        result = github_token(payload)
        if result.get("error"):
            self.reply(400, {
                "error": result.get("error"),
                "error_description": result.get("error_description", ""),
            })
            return

        self.reply(200, {
            "access_token": result.get("access_token"),
            "token_type": result.get("token_type", "bearer"),
            "scope": result.get("scope", ""),
            "expires_in": result.get("expires_in"),
            "refresh_token": result.get("refresh_token"),
            "refresh_token_expires_in": result.get("refresh_token_expires_in"),
        })


if __name__ == "__main__":
    load = load_conf()
    print("blog-oauth on 127.0.0.1:%d, configured=%s" % (
        PORT, bool(load.get("GITHUB_CLIENT_ID")) and bool(load.get("GITHUB_CLIENT_SECRET"))), flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
