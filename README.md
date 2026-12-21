# Intizom

**Демо:** https://intizom-iota.vercel.app

## О проекте (RU)

Intizom — приложение для планирования дня и формирования привычек (по методике «Атомных привычек»). Кроме задач и привычек есть заметки, учёт финансов, фокус-сессии, статистика и режим намаза. Веб-версия и мобильное приложение (Android/iOS) работают с одним API.

**Стек:**
- **Backend:** Python, FastAPI, SQLAlchemy, Alembic (миграции), PostgreSQL (локально можно SQLite), JWT-авторизация, pytest
- **Frontend:** Vue 3, TypeScript, Vite, Tailwind CSS, i18n (узбекский, русский, английский)
- **Мобильная версия:** Capacitor (тот же Vue-код, собирается в APK), локальные уведомления
- **AI-интеграция:** MCP-сервер (`/api/mcp`, `backend/app/mcp_server.py`) с 44 инструментами: AI-ассистент (например, Claude) по токену пользователя управляет задачами, привычками, заметками, финансами и фокус-сессиями
- **Деплой:** Vercel (serverless FastAPI + статический фронтенд) и Docker Compose (PostgreSQL + API + nginx) для VPS

**Что посмотреть в коде:**
- `backend/app/`: API, модели, бизнес-логика (серии/streak, статистика, расчёт времени намаза)
- `backend/app/prayer.py`: астрономический расчёт времени намаза, сверенный с официальным расписанием (`backend/tests/test_prayer.py`)
- `backend/tests/`: тесты API, MCP, статистики и других модулей
- `web/src/`: Vue-приложение (views, components, i18n)
- `mcp/`: мост stdio → HTTP для подключения MCP без внешних библиотек

**Быстрый запуск:**

```bash
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
cp .env.example .env
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000   # API: http://localhost:8000/docs
```

```bash
cd web && npm install && npm run dev   # http://localhost:5173
```

Или целиком через Docker: `cp .env.example .env && docker compose up -d --build`.

Подробная документация ниже, на узбекском языке.

---

Kunlik reja va atom odatlar uchun ilova. Veb versiya: **FastAPI + PostgreSQL** (backend), **Vue 3 + Vite + Tailwind CSS** (frontend). Mobil versiya Capacitor orqali (`web/android`, `web/ios`), xuddi shu API bilan ishlaydi.

```
intizom/
  backend/   FastAPI, SQLAlchemy, Alembic migratsiyalari, MCP server (`/api/mcp`), testlar
  mcp/       Lokal stdio -> HTTP MCP ko'prik (tashqi kutubxonasiz)
  web/       Vue 3 + TypeScript veb ilova, Capacitor (android/, ios/)
  api/       Vercel serverless kirish nuqtasi
  docs/      Qo'llanmalar (jumladan [MCP ulash](docs/mcp.md))
```

## Imkoniyatlar

- **Bugun**: hafta tasmasi, kunlik progress halqasi, odatlar kun vaqti bo'yicha guruhlangan (ertalab, kunduzi, kechqurun), bir bosishda belgilash, hammasi bajarilganda konfetti.
- **Kun rejasi**: vazifalar, vaqt, muhimlik belgisi, ertaga ko'chirish, o'chirib qaytarish.
- **Odatlar**: signal ("qachon va qayerda?"), 2 daqiqalik versiya, hafta kunlari, rang va belgi, 4 haftalik katak, seriya (streak), arxiv.
- **Statistika**: 16 haftalik issiqlik xaritasi, hafta kunlari bo'yicha foiz, har bir odat bo'yicha 30 kunlik foiz, vazifalar bajarilishi.
- **Profil**: "Men qanday odam bo'lishni xohlayman" (shaxsiyatga asoslangan odatlar), yorug' va qorong'i mavzu.
- **Namoz rejimi** (profilda yoqiladi yoki o'chiriladi):
  - 14 ta hudud uchun namoz vaqtlari.
  - "Quyosh yoyi" kartasi: keyingi namozgacha qolgan vaqt, o'qilgan namozlarni belgilash.
  - Odatlarni "Bomdoddan keyin", "Peshindan keyin" kabi namozga bog'lash.
  - Kun rejasini namoz bo'laklari bo'yicha tuzish, har bo'lakdagi bo'sh vaqt ko'rsatiladi.
  - Juma kuni peshin o'rniga Juma ko'rsatiladi.

## Namoz vaqtlari qanday hisoblanadi

`backend/app/prayer.py`: Quyosh holatiga qarab astronomik hisob. Bomdod va xufton burchagi 15.6°, Asr Hanafiy mazhabi bo'yicha. Sozlamalar O'zbekiston rasmiy jadvaliga (namoz-vaqti.uz) moslangan:

- **Toshkent:** 2026-yil noyabr va iyun oylari bilan solishtirilgan (60 kun), barcha vaqtlar ko'pi bilan 1 daqiqa farq qiladi.
- **Boshqa hududlar:** rasmiy jadvaldagi kabi Toshkent vaqtiga doimiy daqiqa farqi qo'shiladi (uzunlik bo'yicha 1° = 4 daqiqa). Masalan, Nukus +39, Andijon −12. Bu ikki shahar bo'yicha tekshirilgan.
- **Yillar:** vaqtlar yildan-yilga deyarli o'zgarmaydi, shuning uchun jadval saqlanmaydi, har safar hisoblanadi.

Tekshiruv: `tests/test_prayer.py`.

## 1. PostgreSQL bazasini tayyorlash (bir marta)

1. pgAdmin yoki `psql` da `intizom` nomli bo'sh baza yarating.
2. `backend/.env` faylini oching va `DATABASE_URL` qatoridagi `PAROL` so'zini o'z parolingiz bilan almashtiring, qator boshidagi `#` belgisini olib tashlang.
3. Jadvallarni yarating:

```bash
cd backend
.venv\Scripts\alembic upgrade head
```

> `DATABASE_URL` berilmasa, backend lokal `backend/intizom.db` (SQLite) faylida ishlaydi.

## 2. Ishga tushirish

Ikkita terminal oching:

```bash
cd backend
.venv\Scripts\python -m uvicorn app.main:app --reload --reload-dir app --port 8000
```

```bash
cd web
npm run dev
```

Brauzerda: http://localhost:5173. API hujjatlari (Swagger): http://localhost:8000/docs

## Birinchi o'rnatish (yangi kompyuterda)

```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
```

```bash
cd web
npm install
```

## Tekshiruvlar

```bash
cd backend
.venv\Scripts\python -m pytest -q
```

```bash
cd web
npm run build
```

## API qisqacha

| Metod | Yo'l | Vazifasi |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login` | Ro'yxatdan o'tish, kirish (JWT) |
| GET/PATCH | `/api/auth/me` | Profil |
| GET/POST | `/api/habits?date=&today=` | Odatlar ro'yxati (seriya va foizlar bilan), yangi odat |
| PATCH/DELETE | `/api/habits/{id}` | Tahrirlash, arxivlash, o'chirish |
| PUT/DELETE | `/api/habits/{id}/logs/{YYYY-MM-DD}` | Kunni bajarilgan deb belgilash yoki bekor qilish |
| GET/POST | `/api/tasks?date=` | Kun vazifalari |
| GET | `/api/tasks/summary?start=&end=` | Kunlar bo'yicha vazifalar soni |
| PATCH/DELETE | `/api/tasks/{id}` | Vazifani o'zgartirish yoki o'chirish |
| GET | `/api/stats?today=&days=` | Statistika |
| GET | `/api/prayer/regions` | 14 ta hudud va Toshkentga nisbatan daqiqa farqi |
| GET | `/api/prayer/day?date=&region=` | Kun uchun namoz vaqtlari va o'qilganlar |
| PUT/DELETE | `/api/prayer/logs/{YYYY-MM-DD}/{fajr\|dhuhr\|asr\|maghrib\|isha}` | Namozni o'qildi deb belgilash yoki bekor qilish |

`today` parametri foydalanuvchi qurilmasidagi sana. Shu sabab seriyalar vaqt mintaqasidan qat'i nazar to'g'ri hisoblanadi.

## Mobil ilova (Android APK)

Mobil ilova Capacitor orqali web ilovani o'raydi: `web/android` (Android) va `web/ios` (iOS, faqat Mac'da yig'iladi).
Kerakli vositalar: JDK 21 va Android SDK (`JAVA_HOME` o'rnatilgan bo'lsin).

1. Telefon va kompyuter bitta Wi-Fi'da bo'lsin. `web/.env.mobile` dagi `VITE_API_URL` kompyuterning IP manzili bo'lsin (`ipconfig`).
2. APK yig'ish:

```bash
cd web; npm run build:mobile
```

```bash
cd web\android; .\gradlew.bat assembleDebug
```

APK: `web/android/app/build/outputs/apk/debug/app-debug.apk`

3. Backend telefondan ko'rinishi uchun `--host 0.0.0.0` bilan ishga tushiriladi:

```bash
cd backend; .venv\Scripts\python -m uvicorn app.main:app --reload --reload-dir app --host 0.0.0.0 --port 8000
```

## Vercel (namoyish uchun)

Frontend va FastAPI bitta Vercel loyihasida ishlaydi: `vercel.json` sahifalarni `web/dist` dan beradi, `/api/*` so'rovlarini `api/index.py` funksiyasiga yo'naltiradi. Baza — tashqi Postgres (masalan, Neon).

1. vercel.com da GitHub bilan kiring va shu reponi **Import** qiling (sozlamalarni o'zgartirmang — `vercel.json` hammasini belgilaydi).
2. Loyiha → **Storage** → **Neon** (Postgres) qo'shing. `DATABASE_URL` o'zi paydo bo'ladi.
3. Loyiha → **Settings → Environment Variables**: `SECRET_KEY` qo'shing. Qiymatini shunday yarating:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
4. **Deployments → Redeploy**. Migratsiyalar birinchi so'rovda o'zi qo'llanadi.

Keyin har bir `git push` avtomatik deploy bo'ladi.

## Docker (server uchun)

Uchta konteyner: **db** (PostgreSQL 16), **api** (FastAPI — ishga tushganda migratsiyalar avtomatik qo'llanadi), **web** (Vue + nginx; `/api`, `/docs` ni backend'ga yo'naltiradi). Baza porti tashqariga ochilmaydi.

```bash
cp .env.example .env        # parol va SECRET_KEY ni o'zgartiring
docker compose up -d --build
```

Sayt: `http://SERVER_IP` · API hujjatlari: `http://SERVER_IP/docs`

**Ma'lumotlar xavfsizligi:** baza `pgdata` volume'ida saqlanadi — `docker compose down` va qayta `up` qilinganda ham yo'qolmaydi. Faqat `docker compose down -v` volume'ni o'chiradi — **uni ishlatmang**.

### VPS'ga o'rnatish (Ubuntu 24.04)

1. Serverga kirish: `ssh root@SERVER_IP`
2. Docker o'rnatish (rasmiy skript): `curl -fsSL https://get.docker.com | sh`
3. Firewall: `ufw allow OpenSSH && ufw allow 80 && ufw allow 443 && ufw enable`
4. Kodni olish: `git clone https://github.com/SuleimanMS2/intizom-app.git intizom && cd intizom`
5. Sozlamalar: `cp .env.example .env && nano .env` — parol va kalitni yozing (`openssl rand -base64 32` bilan yarating).
6. Ishga tushirish: `docker compose up -d --build` → `docker compose ps` (hammasi `healthy` bo'lishi kerak).
7. Yangilash (yangi kod chiqqanda): `git pull && docker compose up -d --build`

Telefondagi ilovada **"Server manzili"** ga `http://SERVER_IP` yoziladi. Domen va HTTPS (Let's Encrypt) — keyingi qadam.

### Zaxira nusxa (backup) va tiklash

```bash
# Zaxira (siqilgan SQL fayl)
mkdir -p backups && docker compose exec -T db pg_dump -U intizom intizom | gzip > backups/intizom-$(date +%F).sql.gz

# Tiklash
gunzip -c backups/intizom-2026-12-01.sql.gz | docker compose exec -T db psql -U intizom intizom

# Har kuni 03:00 da avtomatik zaxira (crontab -e)
0 3 * * * cd /root/intizom && docker compose exec -T db pg_dump -U intizom intizom | gzip > backups/intizom-$(date +\%F).sql.gz
```
