#!/usr/bin/env python3
"""Intizom MCP uchun yengil lokal stdio -> Streamable HTTP ko'prik.

Hech qanday tashqi kutubxona talab qilmaydi (faqat Python 3.10+ standart kutubxonasi).
Claude Desktop, Claude Code, Gemini CLI, Cursor, Codex va boshqa stdio MCP klientlarni
istalgan Intizom serveriga (`INTIZOM_URL`) shaxsiy API kalit (`INTIZOM_TOKEN`) orqali ulaydi.

Muhit o'zgaruvchilari:
  INTIZOM_URL    — Server manzili (masalan, https://intizom.uz yoki http://localhost:8000)
  INTIZOM_TOKEN  — Profilda yaratilgan shaxsiy API kalit (itz_...)
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request


def _write(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _error_response(req_id: object, code: int, message: str) -> None:
    if req_id is None:
        return
    _write({"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}})


def main() -> int:
    base_url = os.environ.get("INTIZOM_URL", "http://localhost:8000").strip().rstrip("/")
    token = os.environ.get("INTIZOM_TOKEN", "").strip()
    if not token:
        sys.stderr.write("Xato: INTIZOM_TOKEN muhit o'zgaruvchisi o'rnatilmagan.\n")
        return 1

    endpoint = base_url if base_url.endswith("/api/mcp") else f"{base_url}/api/mcp"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "intizom-mcp-bridge/0.1.0",
    }

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        req_id = None
        try:
            payload = json.loads(line)
            if isinstance(payload, dict):
                req_id = payload.get("id")
        except json.JSONDecodeError as exc:
            _error_response(None, -32700, f"Noto'g'ri JSON: {exc}")
            continue

        req = urllib.request.Request(
            endpoint, data=line.encode("utf-8"), headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8").strip()
                if not body:
                    continue
                content_type = resp.headers.get("Content-Type", "")
                if "text/event-stream" in content_type:
                    for sse_line in body.splitlines():
                        if sse_line.startswith("data:"):
                            data = sse_line[5:].strip()
                            if data:
                                sys.stdout.write(data + "\n")
                                sys.stdout.flush()
                else:
                    sys.stdout.write(body + "\n")
                    sys.stdout.flush()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace").strip()
            sys.stderr.write(f"HTTP {exc.code}: {detail}\n")
            _error_response(req_id, -32000, f"Server xatosi (HTTP {exc.code}): {detail or exc.reason}")
        except urllib.error.URLError as exc:
            sys.stderr.write(f"Ulanish xatosi: {exc.reason}\n")
            _error_response(req_id, -32000, f"Serverga ulanib bo'lmadi ({endpoint}): {exc.reason}")
        except Exception as exc:  # pragma: no cover
            sys.stderr.write(f"Kutilmagan xato: {exc}\n")
            _error_response(req_id, -32603, str(exc))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
