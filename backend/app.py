"""
FastAPI 应用入口
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.database import init_db
from backend.routers import keys, models, chat, settings, datasets, evaluation, detect, auth, users
import config

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    await init_db()
    yield

app = FastAPI(
    title="提示词测试平台",
    description="LLM 提示词测试与模型性能比对平台",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS 中间件（开发阶段需要）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(keys.router)
app.include_router(models.router)
app.include_router(chat.router)
app.include_router(settings.router)
app.include_router(datasets.router)
app.include_router(evaluation.router)
app.include_router(detect.router)



# 静态文件托管（前端打包产物）
if os.path.exists(config.FRONTEND_DIST_DIR):
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIST_DIR, html=True), name="frontend")

    @app.exception_handler(StarletteHTTPException)
    async def spa_fallback(request, exc):
        if exc.status_code == 404:
            if request.url.path.startswith("/api/"):
                return JSONResponse(status_code=404, content={"detail": exc.detail})
            index_path = os.path.join(config.FRONTEND_DIST_DIR, "index.html")
            if os.path.exists(index_path):
                return FileResponse(index_path)
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "提示词测试平台运行中"}
