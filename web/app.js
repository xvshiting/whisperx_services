// WhisperX Web Service 前端应用
class WhisperXApp {
    constructor() {
        this.currentResult = null;
        this.isStreaming = false;
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.ws = null;
        
        this.initElements();
        this.bindEvents();
    }
    
    initElements() {
        // 获取DOM元素
        this.uploadArea = document.getElementById('uploadArea');
        this.audioFile = document.getElementById('audioFile');
        this.audioUrl = document.getElementById('audioUrl');
        this.language = document.getElementById('language');
        this.granularity = document.getElementById('granularity');
        
        // 文件信息显示元素
        this.uploadContent = document.getElementById('uploadContent');
        this.fileInfo = document.getElementById('fileInfo');
        this.fileName = document.getElementById('fileName');
        this.fileSize = document.getElementById('fileSize');
        this.removeFile = document.getElementById('removeFile');
        
        this.transcribeBtn = document.getElementById('transcribeBtn');
        this.alignBtn = document.getElementById('alignBtn');
        this.transcribeAlignBtn = document.getElementById('transcribeAlignBtn');
        
        this.startStreamBtn = document.getElementById('startStreamBtn');
        this.stopStreamBtn = document.getElementById('stopStreamBtn');
        this.interruptBtn = document.getElementById('interruptBtn');
        this.streamingStatus = document.getElementById('streamingStatus');
        
        this.resultText = document.getElementById('resultText');
        this.resultJson = document.getElementById('resultJson');
        this.copyBtn = document.getElementById('copyBtn');
        this.clearBtn = document.getElementById('clearBtn');
    }
    
    bindEvents() {
        // 文件上传事件
        this.uploadArea.addEventListener('click', () => this.audioFile.click());
        this.uploadArea.addEventListener('dragover', this.handleDragOver.bind(this));
        this.uploadArea.addEventListener('drop', this.handleDrop.bind(this));
        this.audioFile.addEventListener('change', this.handleFileSelect.bind(this));
        this.removeFile.addEventListener('click', this.removeSelectedFile.bind(this));
        
        // 按钮事件
        this.transcribeBtn.addEventListener('click', () => this.handleTranscribe('transcribe'));
        this.alignBtn.addEventListener('click', () => this.handleTranscribe('align'));
        this.transcribeAlignBtn.addEventListener('click', () => this.handleTranscribe('transcribe-align'));
        
        this.startStreamBtn.addEventListener('click', this.startStreaming.bind(this));
        this.stopStreamBtn.addEventListener('click', this.stopStreaming.bind(this));
        this.interruptBtn.addEventListener('click', this.interruptStreaming.bind(this));
        
        this.copyBtn.addEventListener('click', this.copyResult.bind(this));
        this.clearBtn.addEventListener('click', this.clearResult.bind(this));
    }
    
    handleDragOver(e) {
        e.preventDefault();
        this.uploadArea.classList.add('dragover');
    }
    
    handleDrop(e) {
        e.preventDefault();
        this.uploadArea.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            this.audioFile.files = files;
            this.handleFileSelect();
        }
    }
    
    handleFileSelect() {
        const file = this.audioFile.files[0];
        if (file) {
            this.displayFileInfo(file);
            this.showMessage(`已选择文件: ${file.name}`);
        }
    }
    
    displayFileInfo(file) {
        // 显示文件信息
        this.fileName.textContent = file.name;
        this.fileSize.textContent = this.formatFileSize(file.size);
        
        // 切换显示状态
        this.uploadContent.style.display = 'none';
        this.fileInfo.style.display = 'flex';
    }
    
    removeSelectedFile() {
        // 清除文件选择
        this.audioFile.value = '';
        
        // 切换显示状态
        this.uploadContent.style.display = 'block';
        this.fileInfo.style.display = 'none';
        
        this.showMessage('已移除文件');
    }
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
    
    async handleTranscribe(type) {
        const audioFile = this.audioFile.files[0];
        const audioUrl = this.audioUrl.value.trim();
        
        if (!audioFile && !audioUrl) {
            this.showMessage('请选择音频文件或输入音频URL', 'error');
            return;
        }
        
        this.setLoading(true);
        
        try {
            let response;
            
            if (type === 'transcribe') {
                response = await this.callTranscribeAPI(audioFile, audioUrl);
            } else if (type === 'align') {
                response = await this.callAlignAPI(audioFile, audioUrl);
            } else if (type === 'transcribe-align') {
                response = await this.callTranscribeAlignAPI(audioFile, audioUrl);
            }
            
            this.displayResult(response);
            this.showMessage('处理完成！');
            
        } catch (error) {
            console.error('API调用失败:', error);
            this.showMessage(`处理失败: ${error.message}`, 'error');
        } finally {
            this.setLoading(false);
        }
    }
    
    async callTranscribeAPI(audioFile, audioUrl) {
        const formData = new FormData();
        
        if (audioFile) {
            formData.append('audio_file', audioFile);
        }
        
        if (audioUrl) {
            formData.append('audio_url', audioUrl);
        }
        
        // 只有当选择了具体语言时才传递语言参数
        if (this.language.value) {
            formData.append('language', this.language.value);
        }
        
        const response = await fetch('/v1/transcribe', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        return await response.json();
    }
    
    async callAlignAPI(audioFile, audioUrl) {
        const formData = new FormData();
        
        if (audioFile) {
            formData.append('audio_file', audioFile);
        }
        
        if (audioUrl) {
            formData.append('audio_url', audioUrl);
        }
        
        // 对齐需要文本，这里简化处理
        formData.append('transcript', '请提供要对齐的文本');
        // 只有当选择了具体语言时才传递语言参数
        if (this.language.value) {
            formData.append('language', this.language.value);
        }
        formData.append('granularity', this.granularity.value);
        
        const response = await fetch('/v1/align', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        return await response.json();
    }
    
    async callTranscribeAlignAPI(audioFile, audioUrl) {
        const formData = new FormData();
        
        if (audioFile) {
            formData.append('audio_file', audioFile);
        }
        
        if (audioUrl) {
            formData.append('audio_url', audioUrl);
        }
        
        // 只有当选择了具体语言时才传递语言参数
        if (this.language.value) {
            formData.append('language', this.language.value);
        }
        formData.append('granularity', this.granularity.value);
        
        const response = await fetch('/v1/transcribe-align', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        return await response.json();
    }
    
    async startStreaming() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            this.mediaRecorder = new MediaRecorder(stream);
            this.audioChunks = [];
            
            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    this.audioChunks.push(event.data);
                }
            };
            
            this.mediaRecorder.onstop = () => {
                this.stopStreaming();
            };
            
            this.mediaRecorder.start(100); // 每100ms收集一次数据
            this.isStreaming = true;
            
            this.startStreamBtn.disabled = true;
            this.stopStreamBtn.disabled = false;
            this.interruptBtn.disabled = false;
            this.streamingStatus.textContent = '录音中...';
            
            this.showMessage('开始录音，请说话...');
            
        } catch (error) {
            console.error('无法访问麦克风:', error);
            this.showMessage('无法访问麦克风，请检查权限设置', 'error');
        }
    }
    
    stopStreaming() {
        if (this.mediaRecorder && this.isStreaming) {
            this.mediaRecorder.stop();
            this.mediaRecorder.stream.getTracks().forEach(track => track.stop());
            
            this.isStreaming = false;
            this.startStreamBtn.disabled = false;
            this.stopStreamBtn.disabled = true;
            this.interruptBtn.disabled = true;
            this.streamingStatus.textContent = '录音已停止';
            
            this.showMessage('录音已停止');
        }
    }
    
    interruptStreaming() {
        if (this.ws) {
            this.ws.send(JSON.stringify({ type: 'interrupt' }));
        }
        this.showMessage('已发送打断信号');
    }
    
    displayResult(result) {
        this.currentResult = result;
        
        // 显示文本结果
        let textContent = '';
        if (result.segments && result.segments.length > 0) {
            result.segments.forEach((segment, index) => {
                textContent += `[${segment.start.toFixed(2)}s - ${segment.end.toFixed(2)}s] ${segment.text}\n`;
                
                // 显示词级或字符级对齐
                if (segment.words && segment.words.length > 0) {
                    textContent += '  词级对齐: ';
                    segment.words.forEach(word => {
                        textContent += `[${word.start.toFixed(2)}-${word.end.toFixed(2)}]${word.word} `;
                    });
                    textContent += '\n';
                }
                
                if (segment.chars && segment.chars.length > 0) {
                    textContent += '  字符级对齐: ';
                    segment.chars.forEach(char => {
                        textContent += `[${char.start.toFixed(2)}-${char.end.toFixed(2)}]${char.char} `;
                    });
                    textContent += '\n';
                }
                textContent += '\n';
            });
        }
        
        this.resultText.textContent = textContent;
        
        // 显示JSON结果
        this.resultJson.textContent = JSON.stringify(result, null, 2);
        this.resultJson.classList.add('show');
    }
    
    copyResult() {
        if (this.currentResult) {
            navigator.clipboard.writeText(JSON.stringify(this.currentResult, null, 2))
                .then(() => this.showMessage('JSON已复制到剪贴板'))
                .catch(() => this.showMessage('复制失败', 'error'));
        }
    }
    
    clearResult() {
        this.resultText.textContent = '';
        this.resultJson.textContent = '';
        this.resultJson.classList.remove('show');
        this.currentResult = null;
    }
    
    setLoading(loading) {
        const buttons = [this.transcribeBtn, this.alignBtn, this.transcribeAlignBtn];
        
        buttons.forEach(btn => {
            btn.disabled = loading;
            if (loading) {
                btn.classList.add('loading');
                btn.textContent = '处理中...';
            } else {
                btn.classList.remove('loading');
                // 恢复原始按钮文本
                if (btn === this.transcribeBtn) btn.textContent = '仅转写';
                if (btn === this.alignBtn) btn.textContent = '仅对齐';
                if (btn === this.transcribeAlignBtn) btn.textContent = '转写并对齐';
            }
        });
        
        if (loading) {
            this.showMessage('正在处理音频，请稍候...', 'info');
        }
    }
    
    showMessage(message, type = 'info') {
        // 简单的消息显示，可以扩展为toast通知
        console.log(`[${type.toUpperCase()}] ${message}`);
        
        // 创建临时消息元素
        const messageEl = document.createElement('div');
        messageEl.textContent = message;
        messageEl.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            border-radius: 8px;
            color: white;
            font-weight: 600;
            z-index: 1000;
            animation: slideIn 0.3s ease;
        `;
        
        if (type === 'error') {
            messageEl.style.background = '#e74c3c';
        } else {
            messageEl.style.background = '#27ae60';
        }
        
        document.body.appendChild(messageEl);
        
        setTimeout(() => {
            messageEl.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => document.body.removeChild(messageEl), 300);
        }, 3000);
    }
}

// 添加动画样式
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);

// 初始化应用
document.addEventListener('DOMContentLoaded', () => {
    new WhisperXApp();
});
