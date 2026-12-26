"""Serves the game on localhost and answers the agent. Usage: python play.py rule|dinoplay [port]"""
import json, sys, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sim

ROOT = Path(__file__).resolve().parent
PLAYER = sys.argv[1] if len(sys.argv) > 1 else "rule"
if PLAYER == "dinoplay":
    from dinoplay import load_player
    decide = load_player()
else:
    decide = lambda kind, size, y, speed: sim.best_move(kind, size, y, round(speed, 1))

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, body, ctype):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            html = (ROOT / "game" / "index.html").read_text(encoding="utf-8")
            html = "\n".join(l for l in html.splitlines() if "fonts.googleapis" not in l)
            html = html.replace("</body>", '<script src="/agent.js"></script></body>')
            return self.reply(html.encode(), "text/html; charset=utf-8")
        if path == "/agent.js":
            return self.reply((ROOT / "agent.js").read_bytes(), "text/javascript")
        return super().do_GET()

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/decide":
            start = time.perf_counter()
            move, distance = decide(data["kind"], int(data["size"]), int(data["y"]), float(data["speed"]))
            out = {"move": move, "distance": distance, "ms": round((time.perf_counter() - start) * 1000)}
            with open(ROOT / f"decisions-{PLAYER}.jsonl", "a") as f:
                f.write(json.dumps({**data, **out}) + "\n")
        else:
            with open(ROOT / f"scores-{PLAYER}.jsonl", "a") as f:
                f.write(json.dumps(data) + "\n")
            out = {}
        self.reply(json.dumps(out).encode(), "application/json")

port = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
print(f"{PLAYER} on http://127.0.0.1:{port}", flush=True)
ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(ROOT / "game"))).serve_forever()
