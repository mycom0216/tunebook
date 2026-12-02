"""표준 라이브러리 http.server 기반 데모 UI + /api/ask, /api/lint."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from .lint import lint_sql
from .rag import TuneBook

PAGE = """<!doctype html><meta charset="utf-8"><title>TuneBook</title>
<body style="font-family:sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem">
<h1>TuneBook</h1><p>슬로우쿼리 튜닝 사례 질의 (가상 사례 코퍼스, 근거 없으면 기권)</p>
<form onsubmit="go(event)"><input id="q" style="width:75%;padding:.5rem" placeholder="예: OFFSET이 큰 페이징이 느린 이유는?">
<button>질문</button></form><pre id="out" style="white-space:pre-wrap"></pre>
<script>
async function go(e) {
  e.preventDefault();
  const r = await fetch("/api/ask?q=" + encodeURIComponent(q.value));
  const j = await r.json();
  out.textContent = j.text + "\\n\\n" +
    (j.abstained ? "(기권)" : "근거: " + j.citations.map(c => c.chunk_id).join(", "));
}
</script>"""


def make_handler(mate: TuneBook):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query).get("q", [""])[0]
            if u.path == "/api/ask":
                body = json.dumps(mate.ask(q).to_dict(), ensure_ascii=False)
                ctype = "application/json"
            elif u.path == "/api/lint":
                body = json.dumps([f.to_dict() for f in lint_sql(q)], ensure_ascii=False)
                ctype = "application/json"
            else:
                body, ctype = PAGE, "text/html"
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    return H


def serve(mate: TuneBook, port: int = 8000) -> None:
    print(f"TuneBook on http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), make_handler(mate)).serve_forever()
