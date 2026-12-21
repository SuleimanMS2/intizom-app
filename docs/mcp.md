# Intizom MCP (Claude, ChatGPT, Gemini bilan ulash)

Intizom backend'i `/api/mcp` manzilida rasmiy **MCP (Model Context Protocol)** — stateless Streamable HTTP (`json_response=True`) serverini taqdim etadi. Bu Vercel serverless va Docker VPS ikkalasida ham qo'shimcha sozlamasiz ishlaydi.

Shuningdek, faqat `stdio` MCP qo'llab-quvvatlaydigan klientlar uchun tashqi kutubxonasiz yengil ko'prik (`mcp/intizom_mcp.py`) mavjud.

## 1. Shaxsiy API kalit olish

1. Intizom ilovasiga kiring.
2. **Profil → AI ulanish (MCP)** bo'limini oching.
3. **MCP manzili** ni nusxalang (masalan: `https://sizning-domeningiz/api/mcp`).
4. Kalit nomini kiriting (masalan: `Claude`, `ChatGPT`, `Gemini`) va **Yaratish** tugmasini bosing.
5. Chiqqan `itz_...` kalitni nusxalab saqlang — u **faqat bir marta** ko'rsatiladi.

> **Xavfsizlik:** API kalitni hech kimga bermang. Istalgan vaqtda **Profil → AI ulanish (MCP)** dan kalitni o'chirib, AI kirishini to'xtatishingiz mumkin. API kalit bilan yangi API kalit yaratib bo'lmaydi.

## 2. Remote HTTP orqali ulash (tavsiya etiladi)

URL orqali MCP qo'llab-quvvatlaydigan klientlarda (Claude Code, Cursor, Codex, Antigravity, Gemini CLI, remote HTTP connectorlar):

- **URL:** `https://SIZNING_DOMEN/api/mcp`
- **Transport:** Streamable HTTP (`http`)
- **Sarlavha (Header):** `Authorization: Bearer itz_SIZNING_KALIT`

### Claude Code / Cursor / Antigravity / Gemini CLI (`mcp.json` yoki `settings.json`)

```json
{
  "mcpServers": {
    "intizom": {
      "type": "http",
      "url": "https://SIZNING_DOMEN/api/mcp",
      "headers": {
        "Authorization": "Bearer itz_SIZNING_KALIT"
      }
    }
  }
}
```

### Claude.ai va ChatGPT (veb/mobil)

Agar klientingiz custom `Authorization: Bearer` header qabul qilsa, yuqoridagi URL va Bearer kalitni kiriting. *(Eslatma: ba'zi veb-konnektorlar faqat OAuth 2.1 qabul qiladi — bunday holatda OAuth 2.1 alohida bosqichda qo'shiladi yoki desktop klientdan foydalaniladi.)*

## 3. Lokal `stdio` ko'prik orqali ulash (Claude Desktop va boshqalar)

`mcp/intizom_mcp.py` faqat Python 3.10+ standart kutubxonasidan foydalanadi (`pip install` shart emas).

```json
{
  "mcpServers": {
    "intizom": {
      "command": "python3",
      "args": ["/TO'LIQ/YO'L/intizom/mcp/intizom_mcp.py"],
      "env": {
        "INTIZOM_URL": "https://SIZNING_DOMEN",
        "INTIZOM_TOKEN": "itz_SIZNING_KALIT"
      }
    }
  }
}
```

Yoki `uv` bilan paket sifatida:

```bash
uvx --from ./mcp intizom-mcp
```

### To'g'ridan-to'g'ri lokal backend bazasi bilan (`stdio`)

Agar serverni ishga tushirmasdan lokal `backend/` bazasiga ulamoqchi bo'lsangiz:

```bash
cd backend
INTIZOM_TOKEN=itz_SIZNING_KALIT .venv/bin/python -m app.mcp_server
```

## 4. Mavjud tool'lar va promptlar

| Bo'lim | Tool'lar |
|---|---|
| **Umumiy** | `get_today_overview` (bir so'rovda bugungi reja, odatlar, namoz, fokus, moliya) |
| **Profil** | `get_profile`, `update_profile` |
| **Vazifalar** | `list_tasks`, `get_tasks_summary`, `create_task`, `update_task`, `delete_task` |
| **Odatlar** | `list_habits`, `create_habit`, `update_habit`, `delete_habit`, `mark_habit_done`, `unmark_habit_done`, `get_habit_logs`, `move_habit_block`, `reset_habit_block` |
| **Statistika** | `get_stats` |
| **Namoz** | `list_prayer_regions`, `get_prayer_day`, `mark_prayer`, `unmark_prayer` |
| **Qazo** | `get_qaza`, `save_qaza_plan`, `adjust_qaza` |
| **Eslatmalar** | `get_reminders` |
| **Fokus** | `get_focus_stats`, `log_focus_session`, `delete_focus_session` |
| **Qaydlar** | `list_notes`, `get_note`, `create_note`, `update_note`, `delete_note` |
| **Moliya** | `list_finance_categories`, `create_finance_category`, `update_finance_category`, `archive_finance_category`, `list_finance_entries`, `create_finance_entry`, `update_finance_entry`, `delete_finance_entry`, `get_finance_summary` |

**Tayyor promptlar:** `daily_checkin` (kunlik reja tekshiruvi), `evening_review` (kechki sarhisob).
