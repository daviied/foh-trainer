"""Static file server with a password login. Python standard library only."""
import gzip, hashlib, hmac, os, secrets, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent / "static"
PASSWORD = os.environ.get("APP_PASSWORD", "")
KEY = hashlib.sha256((os.environ.get("SECRET_KEY") or secrets.token_hex(32)).encode()
                     + b"\0" + PASSWORD.encode()).digest()  # a new password ends all sessions
DAYS = int(os.environ.get("SESSION_DAYS") or 30)
PROXY = os.environ.get("TRUST_PROXY", "0") == "1"
PORT = int(os.environ.get("PORT") or 8080)
COOKIE = "trainer_session"
PUBLIC = {"/login.html", "/login.css", "/login.js", "/manifest.webmanifest", "/icons/icon.svg", "/icons/icon-192.png",
          "/icons/icon-512.png", "/icons/maskable-512.png", "/fonts/bsc500.woff2", "/fonts/bsc600.woff2", "/fonts/bsc700.woff2"}
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".svg": "image/svg+xml", ".png": "image/png", ".woff2": "font/woff2", ".webmanifest": "application/manifest+json",
         ".txt": "text/plain; charset=utf-8"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
       "manifest-src 'self'; worker-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")

# Only files that exist at start-up are served, so a request cannot leave the static folder.
FILES = {"/" + p.relative_to(ROOT).as_posix(): p for p in ROOT.rglob("*") if p.is_file() and p.suffix in TYPES}
cache, lock = {}, threading.Lock()


def load(path):
    p = FILES[path]
    stamp = p.stat().st_mtime_ns
    with lock:
        hit = cache.get(path)
    if hit and hit[0] == stamp:
        return hit
    raw = p.read_bytes()
    zipped = gzip.compress(raw, 6) if p.suffix in (".html", ".js", ".css", ".svg", ".webmanifest") else None
    hit = (stamp, raw, zipped, '"%s"' % hashlib.sha256(raw).hexdigest()[:20])
    with lock:
        cache[path] = hit
    return hit


def sign(exp):
    return hmac.new(KEY, str(exp).encode(), hashlib.sha256).hexdigest()


def make_session():
    exp = int(time.time()) + DAYS * 86400
    return f"{exp}.{sign(exp)}"


def valid(token):
    exp, _, sig = token.partition(".")
    return exp.isascii() and exp.isdigit() and len(exp) < 13 and hmac.compare_digest(sig.encode(), sign(int(exp)).encode()) and int(exp) > time.time()


class Limiter:
    """Maximum 8 failed logins for each address and 100 in total in 15 minutes."""
    def __init__(self):
        self.t, self.lock = {}, threading.Lock()

    def blocked(self, ip):
        with self.lock:
            old = time.monotonic() - 900
            self.t = {k: v for k, v in ((k, [x for x in v if x > old]) for k, v in self.t.items()) if v}
            return len(self.t.get(ip, ())) >= 8 or sum(map(len, self.t.values())) >= 100

    def fail(self, ip):
        with self.lock:
            self.t.setdefault(ip, []).append(time.monotonic())

    def clear(self, ip):
        with self.lock:
            self.t.pop(ip, None)


limiter = Limiter()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "trainer", ""
    timeout = 20

    def log_message(self, fmt, *args):
        if os.environ.get("ACCESS_LOG") == "1":
            super().log_message(fmt, *args)

    def ip(self):
        if PROXY:  # the last entry is the one that the own proxy added
            f = self.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
            if f:
                return f[:64]
        return self.client_address[0]

    def secure(self):
        return PROXY and self.headers.get("X-Forwarded-Proto", "").lower() == "https"

    def authed(self):
        for part in self.headers.get("Cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE and valid(v):
                return True
        return False

    def reply(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=()):
        self.send_response(code)
        head = {"Content-Type": ctype, "Content-Length": str(len(body)), "Cache-Control": "no-store", "Content-Security-Policy": CSP,
                "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY"}
        head.update(extra)
        for k, v in head.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def go(self, where, extra=()):
        self.reply(303, extra={"Location": where, **dict(extra)})

    def cookie(self, value, age):
        return f"{COOKIE}={value}; Path=/; Max-Age={age}; HttpOnly; SameSite=Lax" + ("; Secure" if self.secure() else "")

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/healthz":
            return self.reply(200, b"ok")
        if path == "/login":
            if self.authed():
                return self.go("./")
            path = "/login.html"
        elif path in ("/", "/index.html"):
            if not self.authed():
                return self.go("login")
            path = "/index.html"
        elif path not in PUBLIC and not self.authed():
            return self.reply(401, b"Log in first")
        if path not in FILES:
            return self.reply(404, b"Not found")
        _, raw, zipped, tag = load(path)
        extra = {"ETag": tag, "Cache-Control": "no-cache", "Vary": "Accept-Encoding, Cookie"}
        if self.headers.get("If-None-Match") == tag:
            self.send_response(304)
            for k, v in extra.items():
                self.send_header(k, v)
            return self.end_headers()
        if zipped and "gzip" in self.headers.get("Accept-Encoding", ""):
            raw, extra["Content-Encoding"] = zipped, "gzip"
        self.reply(200, raw, TYPES[FILES[path].suffix], extra)

    def do_POST(self):
        self.close_connection = True
        path = urlsplit(self.path).path
        if path == "/logout":
            return self.go("login", {"Set-Cookie": self.cookie("", 0)})
        if path != "/login":
            return self.reply(404, b"Not found")
        size = self.headers.get("Content-Length", "")
        if not size.isdigit() or int(size) > 4096:
            return self.reply(413, b"Request too large")
        if limiter.blocked(self.ip()):
            return self.go("login?e=wait")
        form = parse_qs(self.rfile.read(int(size)).decode("utf-8", "replace"), keep_blank_values=True)
        given = form.get("password", [""])[0]
        if hmac.compare_digest(hashlib.sha256(given.encode("utf-8", "replace")).digest(), hashlib.sha256(PASSWORD.encode()).digest()):
            limiter.clear(self.ip())
            return self.go("./", {"Set-Cookie": self.cookie(make_session(), DAYS * 86400)})
        limiter.fail(self.ip())
        time.sleep(.6)
        self.go("login?e=1")


if __name__ == "__main__":
    if len(PASSWORD) < 8 or PASSWORD == "change-this-password":
        sys.exit("Set APP_PASSWORD to your own password (minimum 8 characters).")
    ThreadingHTTPServer.daemon_threads = True
    srv = ThreadingHTTPServer((os.environ.get("HOST", "0.0.0.0"), PORT), Handler)
    print(f"FOH Screen Trainer: port {PORT}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
