import whisperx
from typing import Dict, Any, Optional
from log import logger
from pipelines.audio_utils import audio_processor

class TranscribePipeline:
    """仅转写管道"""
    
    def __init__(self, model_manager):
        self.model_manager = model_manager
    
    async def transcribe(
        self,
        audio_path: str,
        language: Optional[str] = None,
        batch_size: int = 16
    ) -> Dict[str, Any]:
        """执行转写"""
        
        # 只获取ASR模型
        asr_model = self.model_manager.acquire_asr_model()
        
        try:
            # 解码音频
            decoded_path = audio_processor.decode_audio(audio_path)
            
            # 执行转写 - 使用官方方式
            transcribe_params = {
                'audio': decoded_path,
                'batch_size': batch_size
            }
            # 只有当指定了语言时才添加语言参数
            if language:
                transcribe_params['language'] = language
            
            result = asr_model.transcribe(**transcribe_params)
            
            # 获取音频时长
            duration = audio_processor.get_audio_duration(decoded_path)
            
            # 清理临时文件
            audio_processor.cleanup_temp_file(decoded_path)
            
            # 格式化结果
            return {
                "status": "ok",
                "language": result.get("language", language),
                "duration": duration,
                "segments": result.get("segments", []),
                "granularity_used": "segment",
                "notes": []
            }
            
        except Exception as e:
            logger.error(f"转写失败: {e}")
            raise
        finally:
            # 释放模型
            self.model_manager.release_models()
