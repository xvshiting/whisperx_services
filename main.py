import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from log import logger
from config import config
from deps import get_model_manager
from models.manager import model_manager
from api.rest import router as rest_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    logger.info("启动 WhisperX Web 服务...")
    
    # 启动模型清理任务
    await model_manager.start_cleanup_task()
    
    logger.info(f"服务已启动: http://{config.HOST}:{config.PORT}")
    
    yield
    
    # 关闭时
    logger.info("正在关闭服务...")
    await model_manager.stop_cleanup_task()
    logger.info("服务已关闭")

# 创建FastAPI应用
app = FastAPI(
    title="WhisperX Web Service",
    description="基于WhisperX的语音识别和对齐Web服务",
    version="1.0.0",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(rest_router)

# 挂载静态文件（前端页面）
try:
    app.mount("/", StaticFiles(directory="web", html=True), name="web")
except Exception as e:
    logger.warning(f"无法挂载静态文件: {e}")

@app.get("/")
async def root():
    """根路径"""
    return {"message": "WhisperX Web Service", "version": "1.0.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config.HOST,
        port=config.PORT,
        reload=False
    )
