import os
from typing import Optional
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    """应用配置"""
    
    # 服务器配置
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8080"))
    
    # 临时目录
    TMP_DIR: str = os.getenv("TMP_DIR", "/tmp/whisperx_web")
    
    # 模型配置
    MODEL_NAME: str = os.getenv("MODEL_NAME", "base")
    DEVICE: str = os.getenv("DEVICE", "cpu")
    COMPUTE_TYPE: str = os.getenv("COMPUTE_TYPE", "int8")
    MODEL_IDLE_TTL_SECONDS: int = int(os.getenv("MODEL_IDLE_TTL_SECONDS", "600"))
    MAX_ALIGN_MODELS: int = int(os.getenv("MAX_ALIGN_MODELS", "2"))
    
    # 上传限制
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "200"))
    MAX_UPLOAD_BYTES: int = MAX_UPLOAD_MB * 1024 * 1024
    
    # WebSocket 配置
    WS_MAX_CONNECTIONS: int = int(os.getenv("WS_MAX_CONNECTIONS", "16"))
    
    # 流式配置
    DEFAULT_MAX_LATENCY_MS: int = 1200
    DEFAULT_VAD: bool = True
    DEFAULT_PARTIAL_RESULT: bool = True

# 全局配置实例
config = Config()
