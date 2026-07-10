"""FastAPI application assembly for the voice-agent control plane.

  /ws/voice   device-facing WebSocket
  /api/*      admin/dashboard REST API (auth-gated)
  /healthz    public health check
  /           the web dashboard (static SPA)
"""
import logging
import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import db, settings_store, security, logbuf, tools
from .routers import voice, admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("main")

app = FastAPI(title="Voice Agent Control Plane")


@app.on_event("startup")
async def _startup() -> None:
    logbuf.install()
    await db.init_db()
    await settings_store.load()
    await security.ensure_admin_password()
    tools.register_all()
    log.info("Startup complete (agent platform %s)", admin.VERSION)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


app.include_router(voice.router)
app.include_router(admin.router)

# Serve the dashboard SPA last so explicit routes above win. html=True serves
# index.html at "/".
_static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/", StaticFiles(directory=_static_dir, html=True), name="dashboard")
