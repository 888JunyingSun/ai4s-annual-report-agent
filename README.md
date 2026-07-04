# 上市公司年报分析智能体

基于阿里云通义千问（Qwen）的上市公司年报关键信息抽取与财务风险分析系统。

**AI4S 课程大作业项目**

---

## 功能特性

- 📄 支持粘贴年报文本进行分析
- 📤 支持上传 PDF 年报（自动提取文字）
- 🖼️ 支持上传年报截图（调用视觉模型 OCR）
- 🧠 基于通义千问 qwen-plus 的大模型分析
- 🧮 Python 本地财务指标计算（不依赖大模型）
- 📊 Agent 工作流步骤可视化
- 📈 Chart.js 数据可视化图表
- ⚠️ 综合风险评分（0-100）
- 📝 生成专业结构化分析报告
- 📚 内置财务知识库

## 项目结构

```
ai4s-annual-report-agent/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # 包初始化
│   │   ├── main.py              # FastAPI 主入口
│   │   ├── config.py            # 环境变量配置
│   │   ├── qwen_client.py       # 通义千问客户端（OpenAI SDK）
│   │   ├── prompts.py           # 提示词模板
│   │   ├── finance_tools.py     # 财务指标计算工具（纯 Python）
│   │   ├── parser.py            # PDF/图片解析器
│   │   └── report_service.py    # 核心分析服务（Agent 工作流）
│   ├── data/
│   │   └── finance_kb.md        # 财务知识库
│   └── requirements.txt         # Python 依赖
├── frontend/
│   ├── index.html               # 前端页面
│   ├── style.css                # 样式表
│   └── app.js                   # 前端交互逻辑
├── .gitignore
└── README.md
```

## 快速开始

### 1. 环境要求

- Python 3.10+
- pip

### 2. 获取阿里云百炼 API Key

1. 访问 [阿里云百炼控制台](https://bailian.console.aliyun.com/)
2. 开通 DashScope 服务
3. 在 [API Key 管理](https://bailian.console.aliyun.com/#/api-key) 中创建 API Key
4. 复制 API Key 备用

### 3. 配置环境变量

#### 方法 A：创建 .env 文件（推荐）

在项目根目录创建 `.env` 文件：

```bash
DASHSCOPE_API_KEY=sk-your-api-key-here
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
TEXT_MODEL=qwen-plus
VISION_MODEL=qwen3-vl-plus
HOST=0.0.0.0
PORT=8000
DEBUG=false
MAX_UPLOAD_SIZE_MB=20
```

#### 方法 B：直接设置环境变量

**Windows (PowerShell):**
```powershell
$env:DASHSCOPE_API_KEY="sk-your-api-key-here"
```

**Windows (CMD):**
```cmd
set DASHSCOPE_API_KEY=sk-your-api-key-here
```

**Linux/macOS:**
```bash
export DASHSCOPE_API_KEY=sk-your-api-key-here
```

### 4. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 5. 启动服务

```bash
# 在项目根目录下运行
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

或者：

```bash
# 在项目根目录下运行
python backend/app/main.py
```

### 6. 访问应用

打开浏览器访问：**http://localhost:8000**

- 前端页面：http://localhost:8000
- 健康检查：http://localhost:8000/api/health
- API 文档：http://localhost:8000/docs

### 7. 使用示例

页面上点击 **"加载示例"** 按钮，会自动填入一段贵州茅台 2024 年年报的示例文本，直接点击 **"开始分析"** 即可体验完整分析流程。

## 环境变量说明

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `DASHSCOPE_API_KEY` | **必填** 阿里云百炼 API Key | - |
| `DASHSCOPE_BASE_URL` | API Base URL | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| `TEXT_MODEL` | 文本分析模型 | `qwen-plus` |
| `VISION_MODEL` | 视觉识别模型 | `qwen3-vl-plus` |
| `HOST` | 服务监听地址 | `0.0.0.0` |
| `PORT` | 服务端口 | `8000` |
| `DEBUG` | 调试模式 | `false` |
| `MAX_UPLOAD_SIZE_MB` | 上传文件大小限制(MB) | `20` |
| `FINANCE_KB_PATH` | 财务知识库路径 | `backend/data/finance_kb.md` |

## API 接口

### GET /api/health

健康检查

**响应：**
```json
{
  "status": "ok",
  "model": "qwen-plus",
  "vision_model": "qwen3-vl-plus"
}
```

### POST /api/analyze-text

分析年报文本

**请求：**
```json
{
  "text": "年报全文文本..."
}
```

**响应：**
```json
{
  "company_info": {
    "company_name": "公司全称",
    "stock_code": "股票代码",
    ...
  },
  "financial_data": {
    "data": {
      "total_assets": { "current": ..., "previous": ... },
      ...
    }
  },
  "financial_ratios": {
    "liquidity_ratios": { ... },
    "solvency_ratios": { ... },
    "profitability_ratios": { ... },
    "growth_rates": { ... },
    "operational_ratios": { ... },
    "dupont_analysis": { ... },
    "health_score": { "score": 85, "grade": "优秀" }
  },
  "management_changes": {
    "changes": [ ... ]
  },
  "risk_items": [ ... ],
  "risk_score": {
    "score": 35.5,
    "grade": "中等风险",
    "factors": [ ... ]
  },
  "final_report": "Markdown 格式分析报告...",
  "workflow_steps": [
    {
      "step": 0,
      "name": "文本预处理",
      "status": "completed",
      "message": "完成文本清洗，有效字符数: 5230",
      "duration_ms": 2,
      "is_python_calculated": false
    },
    ...
  ],
  "chart_data": {
    "comparison": { ... },
    "profitability": { ... },
    "growth": { ... },
    "risk_score": 85,
    "risk_grade": "优秀"
  },
  "metadata": {
    "text_length": 5230,
    "total_duration_ms": 12500,
    "model": "qwen-plus",
    "analysis_time": "2026-07-03 12:00:00"
  }
}
```

### POST /api/analyze-file

上传 PDF 或图片进行分析（multipart/form-data）

**请求：** `file` 字段包含 PDF 或图片文件

**响应：** 同 `/api/analyze-text`，额外包含 `metadata.source_file` 字段

## Agent 工作流

系统包含 8 步 Agent 工作流：

| 步骤 | 名称 | 执行方式 |
|------|------|----------|
| 0 | 文本预处理 | Python 本地 |
| 1 | 公司信息抽取 | LLM (qwen-plus) |
| 2 | 财务数据抽取 | LLM (qwen-plus) |
| 3 | 财务指标计算 | Python 本地 |
| 4 | 管理层变动分析 | LLM (qwen-plus) |
| 5 | 风险分析 | LLM (qwen-plus) |
| 6 | 风险评分 | Python 本地 |
| 7 | 生成分析报告 | LLM (qwen-plus) |

## 财务指标计算

系统内置 Python 实现的财务指标计算器，支持以下指标：

**偿债能力：**
- 流动比率、速动比率、现金比率
- 资产负债率、产权比率、权益乘数

**盈利能力：**
- 毛利率、净利率、营业利润率
- ROE（净资产收益率）、ROA（总资产收益率）、EPS

**成长性：**
- 营收增长率、净利润增长率
- 总资产增长率、股东权益增长率

**营运能力：**
- 总资产周转率、应收账款周转率、存货周转率

**杜邦分析：**
- ROE = 净利率 × 资产周转率 × 权益乘数

**综合评分：**
- 0-100 分财务健康评分

## 部署说明

### 使用 Gunicorn（Linux）

```bash
pip install gunicorn
gunicorn backend.app.main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

### 使用 Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY frontend/ ./frontend/
WORKDIR /app/backend
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 注意事项

1. **API Key 安全**：绝对不要将 API Key 提交到 Git 仓库
2. **网络要求**：需要能够访问 `dashscope.aliyuncs.com`
3. **文件大小**：默认限制上传文件 20MB
4. **文本长度**：年报文本超过 30000 字符会自动截断，建议分段输入
5. **PDF 解析**：优先使用 PyMuPDF，如未安装则降级为 pdfplumber。扫描版 PDF 建议使用图片上传功能

## 技术栈

- **后端**: FastAPI + Uvicorn
- **AI**: 阿里云百炼 通义千问 (qwen-plus / qwen3-vl-plus)
- **SDK**: OpenAI Python SDK（兼容模式）
- **前端**: 原生 HTML + CSS + JavaScript
- **图表**: Chart.js 4.4
- **PDF 解析**: PyMuPDF / pdfplumber
- **图标**: Emoji（无需额外依赖）

## 许可证

本项目为 AI4S 课程大作业，仅供学习和教育目的使用。
