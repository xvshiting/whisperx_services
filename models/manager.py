import asyncio
import gc
import time
import threading
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
import whisperx
from log import logger
from config import config
import os

@dataclass
class ModelState:
    """模型状态"""
    asr: Optional[Any] = None
    align_models: Dict[str, Tuple[Any, Any]] = None  # language_code -> (model, metadata)
    last_used_ts: float = 0.0
    ref_count: int = 0

class ModelManager:
    """模型管理器 - 懒加载 + 空闲回收"""
    
    def __init__(self):
        self._state = ModelState()
        self._state.align_models = {}
        self._lock = threading.Lock()
        self._cleanup_task: Optional[asyncio.Task] = None
        self.device = config.DEVICE
        self.compute_type = config.COMPUTE_TYPE
        self.max_align_models = config.MAX_ALIGN_MODELS  # 最大缓存对齐模型数量
        
    async def start_cleanup_task(self):
        """启动清理任务"""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info("模型清理任务已启动")
    
    async def stop_cleanup_task(self):
        """停止清理任务"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
            logger.info("模型清理任务已停止")
    
    async def _cleanup_loop(self):
        """清理循环"""
        while True:
            try:
                await asyncio.sleep(60)  # 每分钟检查一次
                await self._cleanup_idle_models()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"清理任务异常: {e}")
    
    async def _cleanup_idle_models(self):
        """清理空闲模型"""
        with self._lock:
            now = time.time()
            if (self._state.ref_count == 0 and 
                now - self._state.last_used_ts > config.MODEL_IDLE_TTL_SECONDS):
                
                if self._state.asr is not None:
                    logger.info("卸载空闲的ASR模型")
                    del self._state.asr
                    self._state.asr = None
                
                if self._state.align_models:
                    logger.info("卸载空闲的对齐模型")
                    for lang, (model, metadata) in self._state.align_models.items():
                        del model
                        del metadata
                    self._state.align_models.clear()
                
                gc.collect()
    
    def _load_asr_model(self) -> Any:
        """加载ASR模型"""
        if self._state.asr is None:
            logger.info(f"加载ASR模型: {config.MODEL_NAME}")
            self._state.asr = whisperx.load_model(
                config.MODEL_NAME,
                device=self.device,
                compute_type=self.compute_type
            )
        return self._state.asr
    
    def _load_align_model(self, language_code: str) -> Tuple[Any, Any]:
        """加载对齐模型和元数据"""
        if language_code not in self._state.align_models:
            # 检查缓存数量限制
            if len(self._state.align_models) >= self.max_align_models:
                # 移除最旧的模型（这里简化处理，实际可以基于使用时间）
                oldest_lang = next(iter(self._state.align_models))
                logger.info(f"缓存已满，移除最旧的对齐模型: {oldest_lang}")
                old_model, old_metadata = self._state.align_models.pop(oldest_lang)
                del old_model
                del old_metadata
            
            logger.info(f"加载对齐模型: {language_code}")
            model, metadata = whisperx.load_align_model(
                language_code=language_code,
                device=self.device
            )
            self._state.align_models[language_code] = (model, metadata)
        
        return self._state.align_models[language_code]
    
    def acquire_asr_model(self) -> Any:
        """只获取ASR模型（增加引用计数）"""
        with self._lock:
            self._state.ref_count += 1
            self._state.last_used_ts = time.time()
            
            return self._load_asr_model()
    
    def acquire_align_models(self, language_code: str) -> Dict[str, Any]:
        """获取对齐模型（增加引用计数）- 在转写完成后调用"""
        with self._lock:
            self._state.ref_count += 1
            self._state.last_used_ts = time.time()
            
            align_model, align_metadata = self._load_align_model(language_code)
            
            return {
                "align": align_model,
                "align_metadata": align_metadata
            }
    
    def release_models(self):
        """释放模型（减少引用计数）"""
        with self._lock:
            if self._state.ref_count > 0:
                self._state.ref_count -= 1
                self._state.last_used_ts = time.time()
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        with self._lock:
            return {
                "asr_loaded": self._state.asr is not None,
                "align_models_loaded": list(self._state.align_models.keys()),
                "align_models_count": len(self._state.align_models),
                "max_align_models": self.max_align_models,
                "ref_count": self._state.ref_count,
                "last_used": self._state.last_used_ts,
                "idle_seconds": time.time() - self._state.last_used_ts
            }

# 全局模型管理器实例
model_manager = ModelManager()
