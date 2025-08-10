# WhisperX FastAPI Web Service

基于 [WhisperX](https://github.com/m-bain/whisperX) 的 FastAPI Web 服务，提供语音识别和对齐功能。

## 功能特性

- 🎤 **文件识别**：支持上传音频文件或URL进行识别
- 🔄 **实时流式识别**：支持实时录音和流式识别（可打断）
- 📝 **仅对齐**：对已有文本进行时间对齐（词级/字符级）
- 🎯 **识别并对齐**：一次性完成识别和时间对齐
- ⚙️ **模型管理**：懒加载 + 空闲自动释放
- 🌐 **Web界面**：现代化的Web前端界面

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境

复制并修改 `.env` 文件：

```bash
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

### 3. 启动服务

```bash
python main.py
```

或者使用 uvicorn：

```bash
uvicorn main:app --host 0.0.0.0 --port 8080
```

### 4. 访问服务

- Web界面：http://localhost:8080
- API文档：http://localhost:8080/docs

## API 接口

### REST API

#### 1. 仅转写

```bash
POST /v1/transcribe
```

**请求参数：**
- `audio_file` 或 `audio_url`：音频文件
- `language`：语言代码（可选，默认"zh"）
- `beam_size`：束搜索大小（可选，默认5）
- `temperature`：采样温度（可选，默认0.0）
- `vad`：是否使用VAD（可选，默认true）

#### 2. 仅对齐

```bash
POST /v1/align
```

**请求参数：**
- `audio_file` 或 `audio_url`：音频文件
- `transcript` 或 `segments`：文本内容
- `language`：语言代码
- `granularity`：对齐粒度（"word" 或 "char"）

#### 3. 转写并对齐

```bash
POST /v1/transcribe-align
```

**请求参数：**
- `audio_file` 或 `audio_url`：音频文件
- `language`：语言代码（可选，默认"zh"）
- `granularity`：对齐粒度（"segment"、"word" 或 "char"）
- `beam_size`：束搜索大小（可选，默认5）
- `temperature`：采样温度（可选，默认0.0）
- `vad`：是否使用VAD（可选，默认true）

### 响应格式

```json
{
  "request_id": "uuid",
  "status": "ok",
  "language": "zh",
  "duration": 12.34,
  "segments": [
    {
      "id": 0,
      "start": 0.10,
      "end": 2.40,
      "text": "你好世界",
      "words": [
        {
          "word": "你好",
          "start": 0.10,
          "end": 0.80,
          "confidence": 0.86
        }
      ],
      "chars": [
        {
          "char": "你",
          "start": 0.10,
          "end": 0.40
        }
      ]
    }
  ],
  "granularity_requested": "char",
  "granularity_used": "char",
  "notes": []
}
```

## 使用示例

### 1. 转写并对齐（字符级）

```bash
curl -X POST http://localhost:8080/v1/transcribe-align \
  -H "Content-Type: application/json" \
  -d '{
    "audio_url": "https://example.com/audio.wav",
    "language": "zh",
    "granularity": "char"
  }'
```

### 2. 仅对齐（词级）

```bash
curl -X POST http://localhost:8080/v1/align \
  -F "audio_file=@/path/to/audio.wav" \
  -F 'transcript=你好，世界。' \
  -F 'granularity=word'
```

### 3. 仅转写

```bash
curl -X POST http://localhost:8080/v1/transcribe \
  -F "audio_file=@/path/to/audio.wav" \
  -F "language=zh" \
  -F "vad=true"
```

## 项目结构

```
whisperx_service/
├── main.py                 # FastAPI 入口
├── config.py               # 配置管理
├── log.py                  # 日志配置
├── deps.py                 # 依赖注入
├── requirements.txt        # 依赖包
├── README.md              # 项目说明
├── models/
│   ├── __init__.py
│   └── manager.py         # 模型管理器
├── pipelines/
│   ├── __init__.py
│   ├── audio_utils.py     # 音频处理
│   ├── transcribe.py      # 仅转写
│   ├── align.py           # 仅对齐
│   └── transcribe_align.py # 转写并对齐
├── api/
│   ├── __init__.py
│   ├── rest.py            # REST API
│   └── schemas.py         # 数据模型
└── web/
    ├── __init__.py
    ├── index.html         # 前端页面
    ├── app.js             # 前端逻辑
    └── styles.css         # 前端样式
```

## 配置说明

### 模型配置

- `MODEL_NAME`：WhisperX模型名称（base, small, medium, large等）
- `DEVICE`：计算设备（cpu, cuda）
- `COMPUTE_TYPE`：计算类型（int8, float16, float32）
- `MODEL_IDLE_TTL_SECONDS`：模型空闲超时时间（秒）

### 服务配置

- `HOST`：服务监听地址
- `PORT`：服务端口
- `TMP_DIR`：临时文件目录
- `MAX_UPLOAD_MB`：最大上传文件大小（MB）
- `WS_MAX_CONNECTIONS`：WebSocket最大连接数

## 开发说明

### 添加新的对齐粒度

1. 在 `api/schemas.py` 中的 `GranularityEnum` 添加新选项
2. 在相应的管道中处理新的粒度类型
3. 更新前端界面

### 扩展模型支持

1. 修改 `models/manager.py` 中的模型加载逻辑
2. 更新配置选项
3. 测试新模型的兼容性

## 故障排除

### 常见问题

1. **模型加载失败**
   - 检查网络连接
   - 确认模型名称正确
   - 检查磁盘空间

2. **音频处理失败**
   - 确认ffmpeg已安装
   - 检查音频文件格式
   - 验证文件完整性

3. **内存不足**
   - 降低模型大小
   - 减少并发请求
   - 调整空闲超时时间

### 日志查看

服务启动后会在控制台输出详细日志，包括：
- 模型加载状态
- 请求处理过程
- 错误信息

## 许可证

本项目基于 MIT 许可证开源。

## 贡献

欢迎提交 Issue 和 Pull Request！
