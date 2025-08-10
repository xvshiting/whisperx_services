from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field
from enum import Enum

class GranularityEnum(str, Enum):
    """对齐粒度枚举"""
    SEGMENT = "segment"
    WORD = "word"
    CHAR = "char"

class TranscribeRequest(BaseModel):
    """转写请求"""
    audio_url: Optional[str] = Field(None, description="音频文件URL")
    language: Optional[str] = Field("zh", description="语言代码")
    beam_size: int = Field(5, ge=1, le=10, description="束搜索大小")
    temperature: float = Field(0.0, ge=0.0, le=2.0, description="采样温度")
    vad: bool = Field(True, description="是否使用VAD")

class AlignRequest(BaseModel):
    """对齐请求"""
    audio_url: Optional[str] = Field(None, description="音频文件URL")
    transcript: Optional[str] = Field(None, description="文本内容")
    segments: Optional[List[Dict[str, Any]]] = Field(None, description="段数据")
    language: str = Field(..., description="语言代码")
    granularity: GranularityEnum = Field(GranularityEnum.WORD, description="对齐粒度")

class TranscribeAlignRequest(BaseModel):
    """转写并对齐请求"""
    audio_url: Optional[str] = Field(None, description="音频文件URL")
    language: Optional[str] = Field("zh", description="语言代码")
    granularity: GranularityEnum = Field(GranularityEnum.WORD, description="对齐粒度")
    beam_size: int = Field(5, ge=1, le=10, description="束搜索大小")
    temperature: float = Field(0.0, ge=0.0, le=2.0, description="采样温度")
    vad: bool = Field(True, description="是否使用VAD")

class WordAlignment(BaseModel):
    """词级对齐"""
    word: str
    start: float
    end: float
    confidence: Optional[float] = None

class CharAlignment(BaseModel):
    """字符级对齐"""
    char: str
    start: float
    end: float
    confidence: Optional[float] = None

class Segment(BaseModel):
    """音频段"""
    id: int
    start: float
    end: float
    text: str
    words: Optional[List[WordAlignment]] = None
    chars: Optional[List[CharAlignment]] = None

class TranscribeResponse(BaseModel):
    """转写响应"""
    request_id: str
    status: str
    language: str
    duration: float
    segments: List[Segment]
    granularity_requested: Optional[str] = None
    granularity_used: str
    notes: List[str] = []

class WSConfigMessage(BaseModel):
    """WebSocket配置消息"""
    type: str = "config"
    language: str = "zh"
    granularity: GranularityEnum = GranularityEnum.WORD
    vad: bool = True
    max_latency_ms: int = 1200
    partial_result: bool = True

class WSControlMessage(BaseModel):
    """WebSocket控制消息"""
    type: str  # "segment_end", "interrupt", "close"

class WSResponse(BaseModel):
    """WebSocket响应"""
    type: str  # "partial", "final", "error"
    segments: Optional[List[Segment]] = None
    granularity_used: Optional[str] = None
    message: Optional[str] = None
