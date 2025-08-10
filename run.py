#!/usr/bin/env python3
"""
WhisperX Web Service 启动脚本
"""

import os
import sys
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="启动 WhisperX Web Service")
    parser.add_argument("--host", default="0.0.0.0", help="服务监听地址")
    parser.add_argument("--port", type=int, default=8080, help="服务端口")
    parser.add_argument("--reload", action="store_true", help="开发模式（自动重载）")
    parser.add_argument("--workers", type=int, default=1, help="工作进程数")
    
    args = parser.parse_args()
    
    # 检查依赖
    try:
        import fastapi
        import uvicorn
        import whisperx
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install -r requirements.txt")
        sys.exit(1)
    
    # 检查ffmpeg
    try:
        import ffmpeg
        # 测试ffmpeg是否可用
        ffmpeg.probe("dummy")
    except Exception:
        print("⚠️  警告: ffmpeg可能未正确安装")
        print("请确保系统已安装ffmpeg: https://ffmpeg.org/download.html")
    
    # 创建临时目录
    tmp_dir = Path("/tmp/whisperx_web")
    tmp_dir.mkdir(exist_ok=True)
    
    print("🚀 启动 WhisperX Web Service...")
    print(f"📍 服务地址: http://{args.host}:{args.port}")
    print(f"📁 临时目录: {tmp_dir}")
    print(f"🔄 开发模式: {'是' if args.reload else '否'}")
    print(f"👥 工作进程: {args.workers}")
    print("=" * 50)
    
    # 启动服务
    try:
        import uvicorn
        uvicorn.run(
            "main:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            workers=args.workers if not args.reload else 1,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 服务已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
