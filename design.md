# WhisperX FastAPI Web Service — Design Document

## 1. 项目简介

基于 python 3.11
本项目基于 [WhisperX](https://github.com/m-bain/whisperX) 封装为一个 **FastAPI** Web 服务，运行在 **CPU + int8** 模式，提供以下功能：

- **文件识别**（上传或 URL）
- **实时流式识别**（可打断）
- **仅对齐**（word/char 粒度）
- **识别并对齐**（word/char 粒度）
- **对齐粒度**通过统一参数 `granularity` 控制
- **模型懒加载** + **空闲 TTL 自动释放**

---

## 2. 架构

```
app/
  main.py                # FastAPI 入口 & lifespan
  config.py              # 配置（模型名、INT8、空闲TTL等）
  log.py
  deps.py                # 依赖注入（ModelManager 单例）
  models/
    manager.py           # ModelManager（ASR/Align 懒加载 + 空闲回收）
  pipelines/
    audio_utils.py       # ffmpeg 解码、重采样、缓存
    transcribe.py        # 仅转写
    align.py             # 仅对齐（word/char）
    transcribe_align.py  # 识别并对齐（word/char）
    streaming.py         # 流式缓冲、VAD、分段、打断
  api/
    rest.py              # /v1/transcribe /v1/align /v1/transcribe-align
    ws.py                # /v1/ws/stream (实时)
    schemas.py           # Pydantic 模型
  web/
    index.html           # 轻量前端
    app.js
    styles.css
```

---

## 3. 模型与对齐策略

- **ASR 模型**  
  - `whisperx.load_model(model_name, device="cpu", compute_type="int8")`
  - 默认使用 `base` 模型，可通过配置调整
- **对齐模型**  
  - `whisperx.load_align_model(language_code, device="cpu")`
  - 粒度：
    - `"word"` → `return_char_alignments=False`
    - `"char"` → `return_char_alignments=True`
    - `"segment"` → 不调用对齐

---

## 4. ModelManager 设计

- **职责**
  - 管理 ASR 模型与对齐模型（懒加载）
  - 多语言对齐模型缓存（可选 LRU）
  - 并发安全
  - 引用计数（防止使用中释放）
  - 空闲 TTL 自动回收（默认 600 秒）
- **状态**
  ```python
  class ModelState:
      asr = None
      align = None
      last_used_ts = 0.0
      ref_count = 0
      loaded_lang = None
  ```

- **回收策略**
  - lifespan 启动后台任务
  - 定期检查：`ref_count==0 and now - last_used_ts > TTL` → 卸载模型，`gc.collect()`

---

## 5. API 设计

### 5.1 REST

#### 1) `POST /v1/transcribe`
- **用途**：仅识别
- **入参**：`audio_file` 或 `audio_url`，可选参数：`language`, `beam_size`, `temperature`, `vad`
- **返回**：段级时间戳（`granularity_used="segment"`）

#### 2) `POST /v1/align`
- **用途**：仅对齐
- **入参**：`audio_file` 或 `audio_url`，`transcript` 或 `segments`，`granularity` ∈ `["word","char"]`
- **返回**：按粒度返回

#### 3) `POST /v1/transcribe-align`
- **用途**：识别并对齐
- **入参**：同上
- **返回**：按粒度返回

---

### 5.2 WebSocket — `WS /v1/ws/stream`

- **控制消息**
  ```json
  {"type":"config","language":"zh","granularity":"char","vad":true,"max_latency_ms":1200,"partial_result":true}
  {"type":"segment_end"}
  {"type":"interrupt"}
  {"type":"close"}
  ```
- **音频消息**：二进制 `PCM16 16k mono` 小块
- **服务端推送**
  ```json
  {"type":"partial", "segments":[...]}
  {"type":"final", "segments":[...], "granularity_used":"char"}
  {"type":"error","message":"..."}
  ```

---

## 6. 返回结构

```json
{
  "request_id": "uuid",
  "status": "ok",
  "language": "zh",
  "duration": 12.34,
  "segments": [
    {
      "id": 0, "start": 0.10, "end": 2.40, "text": "你好世界",
      "words": [
        {"word": "你好", "start": 0.10, "end": 0.80, "confidence": 0.86}
      ],
      "chars": [
        {"char": "你", "start": 0.10, "end": 0.40}
      ]
    }
  ],
  "granularity_requested": "char",
  "granularity_used": "char",
  "notes": []
}
```

---

## 7. 配置

`.env`
```
HOST=0.0.0.0
PORT=8080
TMP_DIR=/tmp/whisperx_web
MODEL_NAME=base
DEVICE=cpu
COMPUTE_TYPE=int8
MODEL_IDLE_TTL_SECONDS=600
MAX_UPLOAD_MB=200
WS_MAX_CONNECTIONS=16
```

---

## 8. 流式策略

- 缓冲 0.8–1.2s 音频后送解码（`max_latency_ms` 可调）
- VAD 可开启
- 支持 `segment_end` 提前输出
- `interrupt` 立即清空缓冲并中止任务

---

## 9. 错误与降级

- 转码失败 → 400
- URL 下载失败 → 422
- 对齐失败 → 自动降级并提示
- 超大文件/并发超限 → 拒绝请求

---

## 10. 前端页面功能

- 文件上传：调用 `/v1/transcribe` 或 `/v1/transcribe-align`
- 实时录音：调用 WS
- 参数选择：语言、粒度
- 实时渲染字幕，支持高亮当前词/字符
- `interrupt` 按钮

---

## 11. 示例调用

**识别并字符级对齐**
```bash
curl -X POST http://localhost:8080/v1/transcribe-align   -H "Content-Type: application/json"   -d '{"audio_url":"https://example.com/a.wav","language":"zh","granularity":"char"}'
```

**仅对齐（已有文本，词级）**
```bash
curl -X POST http://localhost:8080/v1/align   -F "audio_file=@/path/a.wav"   -F 'transcript=你好，世界。'   -F 'granularity=word'
```

---

## 12. 后续可选增强

- 多语言对齐模型 LRU 缓存
- 说话人分离
- 导出 SRT/VTT
- 管理面板
