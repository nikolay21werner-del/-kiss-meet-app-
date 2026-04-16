import os
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from telegram import Update, WebAppInfo, MenuButtonWebApp
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

BASE_DIR = Path(__file__).resolve().parent
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
PUBLIC_URL = os.getenv("PUBLIC_URL", "https://example.com")
APP_URL = f"{PUBLIC_URL.rstrip('/')}/static/miniapp.html"

api = FastAPI(title="Kiss & Meet Telegram Starter")
api.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

tg_app = ApplicationBuilder().token(BOT_TOKEN).build() if BOT_TOKEN else None

class ActionPayload(BaseModel):
    action: str
    target: str | None = None
    value: str | None = None

@api.get("/", response_class=HTMLResponse)
async def root():
    return f"""
    <html><body style='font-family:Arial;padding:24px'>
    <h2>Kiss & Meet starter</h2>
    <p>Mini App URL: <a href='/static/miniapp.html'>/static/miniapp.html</a></p>
    <p>Health: <a href='/health'>/health</a></p>
    </body></html>
    """

@api.get("/health")
async def health():
    return {"ok": True, "bot_configured": bool(BOT_TOKEN), "app_url": APP_URL}

@api.get("/static/miniapp.html")
async def miniapp():
    return FileResponse(BASE_DIR / "static" / "miniapp.html")

@api.post("/api/action")
async def action(payload: ActionPayload):
    return JSONResponse({"ok": True, "echo": payload.model_dump()})

if tg_app:
    async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
        kb = [[{"text": "Открыть игру", "web_app": WebAppInfo(url=APP_URL)}]]
        await update.message.reply_text(
            "Открой мини-приложение кнопкой ниже.",
            reply_markup={"keyboard": kb, "resize_keyboard": True}
        )

    async def app_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(f"Открыть игру: {APP_URL}")

    tg_app.add_handler(CommandHandler("start", start))
    tg_app.add_handler(CommandHandler("app", app_cmd))

    @api.on_event("startup")
    async def on_startup():
        await tg_app.initialize()
        await tg_app.start()
        try:
            await tg_app.bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Играть", web_app=WebAppInfo(url=APP_URL)))
        except Exception:
            pass

    @api.on_event("shutdown")
    async def on_shutdown():
        await tg_app.stop()
        await tg_app.shutdown()
