"""The served arm: the loop's current model behind an OpenAI-compatible chat endpoint.

POST /v1/chat/completions with the last user message written as
``<domain>: <prompt>`` (domain nnps, mag or apedp; the prompt is that
project's task fingerprint) returns up to ``n`` grammar-valid answers, most
likely first, as a JSON list in the message content. GET /v1/models lists the
model. The server binds to 127.0.0.1 only and takes no API key: it is a local
process. ``Client`` gives the same answers in-process or over HTTP, so an agent
can switch between them, or to a real instruct model behind the same API,
without code changes. APEDP-X's own LLM client, which refuses to send keys over
plain http, is left untouched.
"""
from __future__ import annotations

import json
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from . import vocab
from .domains import apedp, maggrav, nnps
from .treesearch import top_k

DOMAINS = {"nnps": nnps, "mag": maggrav, "apedp": apedp}


def answers(scorer, domain: str, prompt: str, n: int = 5) -> list[str]:
    mod = DOMAINS[domain]
    keep = (lambda t: apedp.usable(t) is not None) if mod is apedp else (lambda t: True)
    trees = top_k(scorer, vocab.prompt_ids(domain, prompt), mod.ARITY, mod.MAX_NODES, n, keep)
    if mod is nnps:
        trees = [t[:-1] for t in trees]  # drop the closing <eos>
    return [mod.render(t) for t in trees]


def parse(messages: list[dict[str, Any]]) -> tuple[str, str]:
    users = [m for m in messages if m.get("role") == "user"]
    if not users:
        raise ValueError("no user message")
    text = str(users[-1].get("content", ""))
    domain, sep, prompt = text.partition(":")
    if not sep or domain.strip() not in DOMAINS:
        raise ValueError(f"expected '<domain>: <prompt>' with domain in {sorted(DOMAINS)}")
    return domain.strip(), prompt.strip()


class Server:
    def __init__(self, scorer, model_name: str = "axiom-loop", port: int = 0):
        lock = threading.Lock()
        name = model_name

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # quiet
                pass

            def _send(self, code: int, body: dict[str, Any]) -> None:
                data = json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if self.path.rstrip("/") == "/v1/models":
                    self._send(200, {"object": "list", "data": [{"id": name, "object": "model"}]})
                else:
                    self._send(404, {"error": {"message": "not found"}})

            def do_POST(self):
                if self.path.rstrip("/") != "/v1/chat/completions":
                    return self._send(404, {"error": {"message": "not found"}})
                try:
                    size = int(self.headers.get("Content-Length", 0))
                    if size > 1 << 20:
                        raise ValueError("request too large")
                    req = json.loads(self.rfile.read(size))
                    domain, prompt = parse(req.get("messages", []))
                    n = max(1, min(int(req.get("n", 5)), 20))
                    with lock:
                        out = answers(scorer, domain, prompt, n)
                except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
                    return self._send(400, {"error": {"message": str(exc)}})
                self._send(200, {"object": "chat.completion", "model": name, "choices": [
                    {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": json.dumps(out)}}]})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/v1"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


class Client:
    """Same call in-process (``scorer=``) or against a served endpoint (``base_url=``)."""

    def __init__(self, scorer=None, base_url: str | None = None, model: str = "axiom-loop"):
        if (scorer is None) == (base_url is None):
            raise ValueError("give exactly one of scorer or base_url")
        if base_url is not None:
            parts = urllib.parse.urlsplit(base_url)
            local = parts.scheme == "http" and parts.hostname in ("127.0.0.1", "localhost", "::1")
            if not (local or (parts.scheme == "https" and parts.hostname)):
                raise ValueError("plain http is only allowed to this machine")
        self.scorer, self.base_url, self.model = scorer, base_url, model

    def complete(self, domain: str, prompt: str, n: int = 5) -> list[str]:
        if self.scorer is not None:
            return answers(self.scorer, domain, prompt, n)
        body = json.dumps({"model": self.model, "n": n,
                           "messages": [{"role": "user", "content": f"{domain}: {prompt}"}]}).encode()
        req = urllib.request.Request(self.base_url.rstrip("/") + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(json.loads(r.read())["choices"][0]["message"]["content"])


def main() -> None:
    import argparse
    from . import model as M
    ap = argparse.ArgumentParser(description="Serve an axiom-loop model on 127.0.0.1")
    ap.add_argument("model_dir")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    with Server(M.Scorer(M.load(a.model_dir)), port=a.port) as s:
        print(s.url, flush=True)
        s.thread.join()


if __name__ == "__main__":
    main()
