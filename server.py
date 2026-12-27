"""Eventra local server: serves the site and keeps accounts in users.json,
so an account created in one browser can log in from any other browser."""
import json, os, sys, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(ROOT, "users.json")
BK = os.path.join(ROOT, "bookings.json")
LOCK = threading.Lock()
os.chdir(ROOT)

def load(path=None):
    try:
        with open(path or DB, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, list) else []
    except Exception:
        return []

def save(users, path=None):
    path = path or DB
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

class H(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/users":
            with LOCK:
                return self._json(load())
        if self.path.split("?")[0] == "/api/bookings":
            with LOCK:
                return self._json(load(BK))
        super().do_GET()

    def send_head(self):   # never serve the database files or server code, however the address is written
        name = os.path.basename(self.translate_path(self.path)).lower().rstrip(". ")
        if name.startswith(("users.json", "bookings.json", "server.py")):
            self.send_error(404)
            return None
        return super().send_head()

    def do_POST(self):
        if self.path.split("?")[0] == "/api/bookings":
            try:
                n = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(n) or b"{}")
                new = [b for b in body.get("bookings", []) if isinstance(b, dict) and b.get("id")]
            except Exception:
                return self._json({"error": "bad request"}, 400)
            with LOCK:
                cur = {b["id"]: b for b in load(BK) if isinstance(b, dict) and b.get("id")}
                for b in new:
                    o = cur.get(b["id"])
                    if o is None or (b.get("status") == "cancelled" and o.get("status") != "cancelled"):
                        cur[b["id"]] = {**(o or {}), **b}      # a cancellation always wins
                out = sorted(cur.values(), key=lambda b: str(b.get("at", "")))
                save(out, BK)
                return self._json(out)
        if self.path.split("?")[0] != "/api/users":
            return self.send_error(404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
            new = [u for u in body.get("users", []) if isinstance(u, dict) and u.get("email") and u.get("pass")]
        except Exception:
            return self._json({"error": "bad request"}, 400)
        with LOCK:
            users = load()
            have = {u["email"].lower() for u in users}
            for u in new:
                e = str(u["email"]).strip().lower()
                if e not in have:
                    users.append({k: str(u.get(k, "")) for k in ("name", "email", "phone", "pass")})
                    have.add(e)
            save(users)
            return self._json(users)

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f"Eventra running at http://localhost:{port}/index.html  (keep this window open, Ctrl+C to stop)")
    print("Accounts are saved in users.json, so they work in every browser on this computer.")
    ThreadingHTTPServer(("", port), H).serve_forever()
