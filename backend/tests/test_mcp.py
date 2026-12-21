import json

from conftest import register


def _mcp_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }


def _mcp_call(client, token: str, method: str, params: dict | None = None, req_id: int = 1):
    payload: dict = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        payload["params"] = params
    r = client.post("/api/mcp", headers=_mcp_headers(token), json=payload)
    assert r.status_code == 200, r.text
    return r.json()


def _tool_result(resp: dict):
    assert "error" not in resp, resp
    result = resp["result"]
    assert not result.get("isError"), result
    if "structuredContent" in result and result["structuredContent"] is not None:
        sc = result["structuredContent"]
        return sc["result"] if isinstance(sc, dict) and list(sc.keys()) == ["result"] else sc
    text = result["content"][0]["text"]
    return json.loads(text)


def _create_api_token(client, jwt_headers: dict[str, str], name: str = "Claude") -> dict:
    r = client.post("/api/tokens", headers=jwt_headers, json={"name": name})
    assert r.status_code == 201, r.text
    return r.json()


def test_api_token_lifecycle_and_permissions(client):
    h1 = register(client, "ali@example.com")
    h2 = register(client, "vali@example.com")

    created = _create_api_token(client, h1, "Claude Desktop")
    raw = created["token"]
    assert raw.startswith("itz_")
    assert created["prefix"] == raw[:12]

    # Ro'yxatda xom kalit qaytmaydi
    listed = client.get("/api/tokens", headers=h1)
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert "token" not in listed.json()[0]
    assert listed.json()[0]["name"] == "Claude Desktop"

    # API kalit oddiy endpointlarda ishlaydi
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {raw}"})
    assert me.status_code == 200
    assert me.json()["email"] == "ali@example.com"

    # API kalit bilan yangi API kalit yaratib/ko'rib bo'lmaydi
    assert client.get("/api/tokens", headers={"Authorization": f"Bearer {raw}"}).status_code == 403
    assert (
        client.post(
            "/api/tokens",
            headers={"Authorization": f"Bearer {raw}"},
            json={"name": "Second"},
        ).status_code
        == 403
    )

    # Boshqa foydalanuvchi o'chira olmaydi
    assert client.delete(f"/api/tokens/{created['id']}", headers=h2).status_code == 404

    # O'chirish va undan keyin 401
    assert client.delete(f"/api/tokens/{created['id']}", headers=h1).status_code == 204
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {raw}"}).status_code == 401


def test_mcp_auth_guards(client):
    # Kalitsiz -> 401
    r = client.post("/api/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert r.status_code == 401

    # Noto'g'ri kalit -> 401
    r = client.post(
        "/api/mcp",
        headers=_mcp_headers("itz_not_a_real_token"),
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert r.status_code == 401


def test_mcp_initialize_and_end_to_end_tools(client):
    h = register(client, "ali@example.com")
    # Namoz va moliya bo'limlarini yoqamiz (get_today_overview da ko'rinishi uchun)
    assert client.patch("/api/auth/me", headers=h, json={"prayer_mode": True, "show_finance": True}).status_code == 200
    tok = _create_api_token(client, h, "Gemini")["token"]

    # Initialize
    init = _mcp_call(
        client,
        tok,
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "pytest", "version": "0.1.0"},
        },
    )
    assert init["result"]["serverInfo"]["name"] == "intizom"

    # Tools & Prompts
    tools_resp = _mcp_call(client, tok, "tools/list")
    tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
    for expected in (
        "get_today_overview",
        "create_task",
        "update_task",
        "delete_task",
        "create_habit",
        "mark_habit_done",
        "get_prayer_day",
        "mark_prayer",
        "get_qaza",
        "log_focus_session",
        "create_note",
        "create_finance_entry",
        "get_finance_summary",
    ):
        assert expected in tool_names

    prompts_resp = _mcp_call(client, tok, "prompts/list")
    assert {p["name"] for p in prompts_resp["result"]["prompts"]} >= {"daily_checkin", "evening_review"}

    day = "2026-12-18"

    # Vazifa yaratish va belgilash
    task = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "create_task", "arguments": {"title": "Kitob o'qish", "date": day, "important": True}})
    )
    assert task["title"] == "Kitob o'qish"
    assert task["done"] is False

    updated = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "update_task", "arguments": {"task_id": task["id"], "done": True}})
    )
    assert updated["done"] is True

    # Odat yaratish va bajarish
    habit = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "create_habit", "arguments": {"name": "Yugurish", "time_of_day": "morning", "start_date": day}})
    )
    marked = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "mark_habit_done", "arguments": {"habit_id": habit["id"], "date": day}})
    )
    assert marked["done"] is True

    # Namoz belgilash
    prayer_day = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "mark_prayer", "arguments": {"prayer_name": "fajr", "date": day}})
    )
    assert "fajr" in prayer_day["done"]

    # Fokus sessiya
    session = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "log_focus_session", "arguments": {"minutes": 25, "date": day, "task_id": task["id"]}})
    )
    assert session["minutes"] == 25

    # Qayd yaratish (TipTap JSON avtomatik yaratiladi)
    note = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "create_note", "arguments": {"title": "Reja", "text": "Salom\nDunyo"}})
    )
    assert note["content_text"] == "Salom\nDunyo"
    assert json.loads(note["content"])["type"] == "doc"

    # Moliya yozuvi
    entry = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "create_finance_entry", "arguments": {"kind": "expense", "amount": 45000, "date": day, "note": "Tushlik"}})
    )
    assert entry["amount"] == 45000

    # Kunlik umumiy ko'rinish
    overview = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "get_today_overview", "arguments": {"date": day}})
    )
    assert len(overview["tasks"]) == 1
    assert len(overview["habits"]) == 1
    assert "fajr" in overview["prayer"]["done"]
    assert overview["focus"]["minutes"] == 25
    assert overview["finance_today"]["expense"] == 45000

    # Boshqa foydalanuvchi izolyatsiyasi
    h2 = register(client, "vali@example.com")
    tok2 = _create_api_token(client, h2, "Vali AI")["token"]
    other_tasks = _tool_result(
        _mcp_call(client, tok2, "tools/call", {"name": "list_tasks", "arguments": {"date": day}})
    )
    assert other_tasks == []

    # Vazifani o'chirish
    deleted = _tool_result(
        _mcp_call(client, tok, "tools/call", {"name": "delete_task", "arguments": {"task_id": task["id"]}})
    )
    assert deleted == {"deleted": True, "id": task["id"]}
