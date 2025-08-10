import whisperx
from typing import Dict, Any, List, Union, Optional
from log import logger
from pipelines.audio_utils import audio_processor

class AlignPipeline:
    """仅对齐管道"""
    
    def __init__(self, model_manager):
        self.model_manager = model_manager
    
    async def align(
        self,
        audio_path: str,
        transcript: Union[str, List[Dict[str, Any]]],
        language: Optional[str] = None,
        granularity: str = "word"
    ) -> Dict[str, Any]:
        """执行对齐"""
        
        # 对齐需要语言代码，如果没有提供则使用默认值
        if not language:
            language = "zh"  # 默认使用中文
        
        # 只获取对齐模型
        align_models = self.model_manager.acquire_align_models(language)
        
        try:
            # 解码音频
            decoded_path = audio_processor.decode_audio(audio_path)
            
            # 准备文本数据
            if isinstance(transcript, str):
                # 字符串格式，需要分段
                segments = [{"text": transcript, "start": 0.0, "end": 0.0}]
            else:
                # 已经是段格式
                segments = transcript
            
            # 执行对齐 - 使用缓存的模型
            result = whisperx.align(
                segments,
                align_models["align"],
                align_models["align_metadata"],
                decoded_path,
                device=self.model_manager.device,
                return_char_alignments=(granularity == "char")
            )
            
            # 获取音频时长
            duration = audio_processor.get_audio_duration(decoded_path)
            
            # 清理临时文件
            audio_processor.cleanup_temp_file(decoded_path)
            
            # 格式化结果
            return {
                "status": "ok",
                "language": language,
                "duration": duration,
                "segments": result.get("segments", []),
                "granularity_requested": granularity,
                "granularity_used": granularity,
                "notes": []
            }
            
        except Exception as e:
            logger.error(f"对齐失败: {e}")
            raise
        finally:
            # 释放模型
            self.model_manager.release_models()
