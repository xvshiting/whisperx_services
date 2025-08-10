import whisperx
from typing import Dict, Any, Optional
from log import logger
from pipelines.audio_utils import audio_processor

class TranscribeAlignPipeline:
    """转写并对齐管道"""
    
    def __init__(self, model_manager):
        self.model_manager = model_manager
    
    async def transcribe_align(
        self,
        audio_path: str,
        language: Optional[str] = None,
        granularity: str = "word",
        batch_size: int = 16
    ) -> Dict[str, Any]:
        """执行转写并对齐"""
        
        # 先只获取ASR模型进行转写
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
            
            # 如果请求segment粒度，直接返回转写结果
            if granularity == "segment":
                duration = audio_processor.get_audio_duration(decoded_path)
                audio_processor.cleanup_temp_file(decoded_path)
                
                return {
                    "status": "ok",
                    "language": result.get("language", language),
                    "duration": duration,
                    "segments": result.get("segments", []),
                    "granularity_requested": granularity,
                    "granularity_used": granularity,
                    "notes": []
                }
            
            # 执行对齐 - 只在需要时加载对齐模型
            try:
                # 获取对齐模型
                align_models = self.model_manager.acquire_align_models(result.get("language", language or "zh"))
                
                # 执行对齐
                aligned_result = whisperx.align(
                    result["segments"],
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
                
                return {
                    "status": "ok",
                    "language": result.get("language", language),
                    "duration": duration,
                    "segments": aligned_result.get("segments", []),
                    "granularity_requested": granularity,
                    "granularity_used": granularity,
                    "notes": []
                }
                
            except Exception as align_error:
                logger.warning(f"对齐失败，降级为仅转写: {align_error}")
                
                # 对齐失败，降级为仅转写
                duration = audio_processor.get_audio_duration(decoded_path)
                audio_processor.cleanup_temp_file(decoded_path)
                
                return {
                    "status": "ok",
                    "language": result.get("language", language),
                    "duration": duration,
                    "segments": result.get("segments", []),
                    "granularity_requested": granularity,
                    "granularity_used": "segment",
                    "notes": [f"对齐失败，已降级为段级结果: {str(align_error)}"]
                }
            
        except Exception as e:
            logger.error(f"转写并对齐失败: {e}")
            raise
        finally:
            # 释放模型
            self.model_manager.release_models()
