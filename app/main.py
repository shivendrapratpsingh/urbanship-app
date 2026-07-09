import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import HTTPException as StarletteHTTPException, RequestValidationError

from . import config, db
from .tracking_sync import start_tracking_sync_job
from .routes import auth, shipments, notifications, warehouses, carriers, analytics

STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    task = asyncio.create_task(start_tracking_sync_job())
    yield
    task.cancel()


app = FastAPI(title="Urbanship Connector (Python)", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# The mobile app's api.ts expects error responses shaped {"error": "..."},
# matching the original Node/Express connector — FastAPI's default is
# {"detail": "..."}, so translate it here rather than touching every route.
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"error": str(exc.errors())})


@app.get("/health")
def health():
    return {"ok": True}


app.include_router(auth.router)
app.include_router(shipments.router)
app.include_router(notifications.router)
app.include_router(warehouses.router)
app.include_router(carriers.router)
app.include_router(analytics.router)


# Serve the app's web build (mobile-app exported via `expo export --platform
# web`, copied into ./static) from this SAME server, so there's just one
# URL for everyone — no separate frontend host needed. Mounted last so it
# never shadows the API routes above.
if os.path.isdir(STATIC_DIR):
    app.mount("/_expo", StaticFiles(directory=os.path.join(STATIC_DIR, "_expo")), name="expo-assets")
    app.mount("/assets", StaticFiles(directory=os.path.join(STATIC_DIR, "assets")), name="assets")

    @app.get("/favicon.ico")
    def favicon():
        return FileResponse(os.path.join(STATIC_DIR, "favicon.ico"))

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=config.server.port, reload=True)
