import uuid
import tempfile
import os
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import JSONResponse
from log import logger
from config import config
from deps import get_model_manager
from models.manager import ModelManager
from pipelines.transcribe import TranscribePipeline
from pipelines.align import AlignPipeline
from pipelines.transcribe_align import TranscribeAlignPipeline
from pipelines.audio_utils import audio_processor
from api.schemas import (
    TranscribeRequest, AlignRequest, TranscribeAlignRequest,
    TranscribeResponse, Segment, WordAlignment, CharAlignment
)

router = APIRouter(prefix="/v1")

def _convert_segments(segments_data: list) -> list[Segment]:
    """转换段数据为Pydantic模型"""
    segments = []
    for i, seg in enumerate(segments_data):
        words = None
        chars = None
        
        if "words" in seg:
            words = [
                WordAlignment(
                    word=w["word"],
                    start=w["start"],
                    end=w["end"],
                    confidence=w.get("confidence")
                ) for w in seg["words"]
            ]
        
        if "chars" in seg:
            chars = [
                CharAlignment(
                    char=c["char"],
                    start=c["start"],
                    end=c["end"],
                    confidence=c.get("confidence")
                ) for c in seg["chars"]
            ]
        
        segments.append(Segment(
            id=i,
            start=seg["start"],
            end=seg["end"],
            text=seg["text"],
            words=words,
            chars=chars
        ))
    
    return segments

@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(
    audio_file: Optional[UploadFile] = File(None),
    audio_url: Optional[str] = Form(None),
    language: Optional[str] = Form(None),
    batch_size: int = Form(16),
    model_manager: ModelManager = Depends(get_model_manager)
):
    """仅转写"""
    
    request_id = str(uuid.uuid4())
    logger.info(f"转写请求: {request_id}")
    
    try:
        # 处理音频文件
        if audio_file:
            # 保存上传的文件
            temp_file = tempfile.NamedTemporaryFile(delete=False, dir=config.TMP_DIR)
            content = await audio_file.read()
            temp_file.write(content)
            temp_file.close()
            audio_path = temp_file.name
        elif audio_url:
            audio_path = await audio_processor.download_audio(audio_url)
        else:
            raise HTTPException(status_code=400, detail="需要提供audio_file或audio_url")
        
        # 执行转写
        pipeline = TranscribePipeline(model_manager)
        result = await pipeline.transcribe(
            audio_path=audio_path,
            language=language,
            batch_size=batch_size
        )
        
        # 清理临时文件
        audio_processor.cleanup_temp_file(audio_path)
        
        # 转换响应格式
        segments = _convert_segments(result["segments"])
        
        return TranscribeResponse(
            request_id=request_id,
            status=result["status"],
            language=result["language"],
            duration=result["duration"],
            segments=segments,
            granularity_used=result["granularity_used"],
            notes=result["notes"]
        )
        
    except Exception as e:
        logger.error(f"转写失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/align", response_model=TranscribeResponse)
async def align(
    audio_file: Optional[UploadFile] = File(None),
    audio_url: Optional[str] = Form(None),
    transcript: Optional[str] = Form(None),
    segments: Optional[str] = Form(None),
    language: Optional[str] = Form(None),
    granularity: str = Form("word"),
    model_manager: ModelManager = Depends(get_model_manager)
):
    """仅对齐"""
    
    request_id = str(uuid.uuid4())
    logger.info(f"对齐请求: {request_id}")
    
    try:
        # 处理音频文件
        if audio_file:
            # 保存上传的文件
            temp_file = tempfile.NamedTemporaryFile(delete=False, dir=config.TMP_DIR)
            content = await audio_file.read()
            temp_file.write(content)
            temp_file.close()
            audio_path = temp_file.name
        elif audio_url:
            audio_path = await audio_processor.download_audio(audio_url)
        else:
            raise HTTPException(status_code=400, detail="需要提供audio_file或audio_url")
        
        # 准备文本数据
        if transcript:
            text_data = transcript
        elif segments:
            import json
            text_data = json.loads(segments)
        else:
            raise HTTPException(status_code=400, detail="需要提供transcript或segments")
        
        # 执行对齐
        pipeline = AlignPipeline(model_manager)
        result = await pipeline.align(
            audio_path=audio_path,
            transcript=text_data,
            language=language or "zh",  # 如果没有提供语言，使用默认值
            granularity=granularity
        )
        
        # 清理临时文件
        audio_processor.cleanup_temp_file(audio_path)
        
        # 转换响应格式
        segments_result = _convert_segments(result["segments"])
        
        return TranscribeResponse(
            request_id=request_id,
            status=result["status"],
            language=result["language"],
            duration=result["duration"],
            segments=segments_result,
            granularity_requested=granularity,
            granularity_used=result["granularity_used"],
            notes=result["notes"]
        )
        
    except Exception as e:
        logger.error(f"对齐失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/transcribe-align", response_model=TranscribeResponse)
async def transcribe_align(
    audio_file: Optional[UploadFile] = File(None),
    audio_url: Optional[str] = Form(None),
    language: Optional[str] = Form(None),
    granularity: str = Form("word"),
    batch_size: int = Form(16),
    model_manager: ModelManager = Depends(get_model_manager)
):
    """转写并对齐"""
    
    request_id = str(uuid.uuid4())
    logger.info(f"转写并对齐请求: {request_id}")
    
    try:
        # 处理音频文件
        if audio_file:
            # 保存上传的文件
            temp_file = tempfile.NamedTemporaryFile(delete=False, dir=config.TMP_DIR)
            content = await audio_file.read()
            temp_file.write(content)
            temp_file.close()
            audio_path = temp_file.name
        elif audio_url:
            audio_path = await audio_processor.download_audio(audio_url)
        else:
            raise HTTPException(status_code=400, detail="需要提供audio_file或audio_url")
        
        # 执行转写并对齐
        pipeline = TranscribeAlignPipeline(model_manager)
        result = await pipeline.transcribe_align(
            audio_path=audio_path,
            language=language,
            granularity=granularity,
            batch_size=batch_size
        )
        
        # 清理临时文件
        audio_processor.cleanup_temp_file(audio_path)
        
        # 转换响应格式
        segments = _convert_segments(result["segments"])
        
        return TranscribeResponse(
            request_id=request_id,
            status=result["status"],
            language=result["language"],
            duration=result["duration"],
            segments=segments,
            granularity_requested=granularity,
            granularity_used=result["granularity_used"],
            notes=result["notes"]
        )
        
    except Exception as e:
        logger.error(f"转写并对齐失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "service": "whisperx-web"}

@router.get("/model-info")
async def model_info(model_manager: ModelManager = Depends(get_model_manager)):
    """获取模型信息"""
    return model_manager.get_model_info()
