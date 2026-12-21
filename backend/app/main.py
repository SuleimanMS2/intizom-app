from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.routing import Route

from .config import settings
from .i18n import request_lang, translate
from .mcp_server import McpAsgiApp
from .routers import admin, auth, feedback, finance, focus, habits, notes, prayer, qaza, reminders, stats, tasks, tokens

app = FastAPI(
    title="Intizom API",
    version="0.1.0",
    description="Kunlik reja va atom odatlar uchun API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"],
)

@app.exception_handler(StarletteHTTPException)
async def localized_http_error(request: Request, exc: StarletteHTTPException):
    """HTTP xato xabarini Accept-Language bo'yicha tarjima qiladi."""
    detail = exc.detail
    if isinstance(detail, str):
        detail = translate(detail, request_lang(request))
    return JSONResponse({"detail": detail}, status_code=exc.status_code, headers=getattr(exc, "headers", None))


app.include_router(auth.router)
app.include_router(habits.router)
app.include_router(tasks.router)
app.include_router(stats.router)
app.include_router(prayer.router)
app.include_router(qaza.router)
app.include_router(notes.router)
app.include_router(reminders.router)
app.include_router(focus.router)
app.include_router(finance.router)
app.include_router(feedback.router)
app.include_router(admin.router)
app.include_router(tokens.router)

# Remote MCP (Streamable HTTP, stateless) — Claude, ChatGPT, Gemini va boshqa AI klientlar uchun
_mcp_app = McpAsgiApp()
app.router.routes.append(Route("/api/mcp", _mcp_app, methods=["GET", "POST", "DELETE"], include_in_schema=False))
app.router.routes.append(Route("/api/mcp/", _mcp_app, methods=["GET", "POST", "DELETE"], include_in_schema=False))


@app.get("/api/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}
