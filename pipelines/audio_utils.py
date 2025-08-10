import os
import tempfile
import asyncio
from typing import Optional, Tuple
import ffmpeg
import httpx
import aiofiles
from log import logger
from config import config

class AudioProcessor:
    """音频处理工具"""
    
    def __init__(self):
        # 确保临时目录存在
        os.makedirs(config.TMP_DIR, exist_ok=True)
    
    async def download_audio(self, url: str) -> str:
        """下载音频文件"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                
                # 创建临时文件
                suffix = self._get_file_extension(url)
                temp_file = tempfile.NamedTemporaryFile(
                    suffix=suffix,
                    dir=config.TMP_DIR,
                    delete=False
                )
                
                await aiofiles.open(temp_file.name, 'wb').write(response.content)
                logger.info(f"音频文件已下载: {url} -> {temp_file.name}")
                return temp_file.name
                
        except Exception as e:
            logger.error(f"下载音频文件失败: {url}, 错误: {e}")
            raise ValueError(f"无法下载音频文件: {url}")
    
    def _get_file_extension(self, url: str) -> str:
        """从URL获取文件扩展名"""
        # 尝试从URL路径获取扩展名
        path = url.split('?')[0]  # 移除查询参数
        if '.' in path:
            ext = path.split('.')[-1].lower()
            if ext in ['wav', 'mp3', 'm4a', 'flac', 'ogg', 'webm']:
                return f'.{ext}'
        
        # 默认返回.wav
        return '.wav'
    
    def decode_audio(self, input_path: str, output_path: Optional[str] = None) -> str:
        """解码音频为16kHz单声道WAV"""
        try:
            if output_path is None:
                output_path = tempfile.mktemp(suffix='.wav', dir=config.TMP_DIR)
            
            # 使用ffmpeg解码
            stream = ffmpeg.input(input_path)
            stream = ffmpeg.output(
                stream,
                output_path,
                acodec='pcm_s16le',  # 16-bit PCM
                ac=1,                # 单声道
                ar=16000,            # 16kHz采样率
                loglevel='error'
            )
            
            ffmpeg.run(stream, overwrite_output=True, quiet=True)
            logger.info(f"音频解码完成: {input_path} -> {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"音频解码失败: {input_path}, 错误: {e}")
            raise ValueError(f"音频解码失败: {input_path}")
    
    def get_audio_duration(self, audio_path: str) -> float:
        """获取音频时长（秒）"""
        try:
            probe = ffmpeg.probe(audio_path)
            duration = float(probe['format']['duration'])
            return duration
        except Exception as e:
            logger.error(f"获取音频时长失败: {audio_path}, 错误: {e}")
            return 0.0
    
    def cleanup_temp_file(self, file_path: str):
        """清理临时文件"""
        try:
            if os.path.exists(file_path):
                os.unlink(file_path)
                logger.debug(f"临时文件已清理: {file_path}")
        except Exception as e:
            logger.warning(f"清理临时文件失败: {file_path}, 错误: {e}")

# 全局音频处理器实例
audio_processor = AudioProcessor()
