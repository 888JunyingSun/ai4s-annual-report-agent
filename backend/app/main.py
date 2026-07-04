"""
FastAPI 主入口
提供年报分析 API 接口
"""

import logging
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import get_config
from .parser import FileParser
from .report_service import ReportService

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="上市公司年报分析智能体",
    description="基于阿里云通义千问的年报关键信息抽取与财务风险分析系统",
    version="1.0.0",
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件服务：前端页面
frontend_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "frontend",
)
if os.path.isdir(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

# 服务实例（延迟初始化）
_service: ReportService | None = None


def get_service() -> ReportService:
    """获取分析服务单例"""
    global _service
    if _service is None:
        _service = ReportService()
    return _service


# ============================================================
# API 路由
# ============================================================


@app.get("/")
async def index():
    """返回前端页面"""
    index_path = os.path.join(frontend_dir, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path)
    return JSONResponse(
        {"message": "前端页面未找到，请确保 frontend/index.html 存在"},
        status_code=404,
    )


@app.get("/api/health")
async def health_check():
    """健康检查"""
    try:
        config = get_config()
        return {
            "status": "ok",
            "model": config.text_model,
            "vision_model": config.vision_model,
        }
    except Exception as e:
        return JSONResponse(
            {"status": "error", "message": str(e)},
            status_code=500,
        )


@app.post("/api/analyze-text")
async def analyze_text(payload: dict[str, Any]):
    """
    分析年报文本

    请求体:
        {"text": "年报全文文本..."}

    返回:
        结构化分析结果 JSON
    """
    text = payload.get("text", "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="年报文本不能为空")

    if len(text) < 100:
        raise HTTPException(
            status_code=400,
            detail=f"年报文本过短（{len(text)}字符），请提供完整的年报内容",
        )

    logger.info("收到文本分析请求，文本长度: %d", len(text))

    try:
        service = get_service()
        result = await service.analyze_text(text)
        return JSONResponse(result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("文本分析失败")
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@app.post("/api/analyze-file")
async def analyze_file(file: UploadFile = File(...)):
    """
    上传 PDF 或图片文件进行分析

    支持格式:
        - PDF (.pdf): 使用 PyMuPDF 或 pdfplumber 提取文字
        - 图片 (.png, .jpg, .jpeg, .gif, .bmp, .webp): 使用视觉模型提取文字

    返回:
        结构化分析结果 JSON
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")

    config = get_config()
    filename = file.filename

    # 读取文件内容
    try:
        file_bytes = await file.read()
    except Exception as e:
        logger.error("读取上传文件失败: %s", e)
        raise HTTPException(status_code=400, detail=f"读取文件失败: {e}")

    # 检查文件大小
    if len(file_bytes) > config.max_upload_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"文件过大（{len(file_bytes) / 1024 / 1024:.1f}MB），"
            f"最大允许 {config.max_upload_size_mb}MB",
        )

    logger.info(
        "收到文件分析请求: %s, 大小: %d bytes", filename, len(file_bytes)
    )

    try:
        if FileParser.is_pdf(filename):
            # PDF 文件：提取文字后分析
            text = await FileParser.parse_pdf(file_bytes)
            if not text.strip():
                raise HTTPException(
                    status_code=400,
                    detail="PDF 中未提取到文字，可能是扫描版 PDF，请尝试图片上传",
                )
            service = get_service()
            result = await service.analyze_file(text, filename)

        elif FileParser.is_image(filename):
            # 图片文件：使用视觉模型识别文字后分析
            image_base64 = FileParser.bytes_to_base64(file_bytes)
            mime_type = FileParser.get_mime_type(filename)

            from .qwen_client import QwenClient

            client = QwenClient()
            ocr_text = client.chat_vision(
                system_prompt=(
                    "你是一个专业的 OCR 和文档理解助手。"
                    "请识别图片中的所有文字内容，包括表格。"
                    "如果是财务报表，请尽量保持表格结构。"
                    "直接输出识别的文字，不要添加额外说明。"
                ),
                image_base64=image_base64,
                mime_type=mime_type,
                temperature=0.1,
                max_tokens=4096,
            )

            if not ocr_text.strip():
                raise HTTPException(
                    status_code=400,
                    detail="图片中未识别到文字内容，请确认图片清晰度",
                )

            service = get_service()
            result = await service.analyze_file(ocr_text, filename)
            # 标记使用了视觉模型
            result["metadata"]["ocr_method"] = "vision_model"

        else:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件格式: {filename}，请上传 PDF 或图片文件",
            )

        return JSONResponse(result)

    except HTTPException:
        raise
    except ImportError as e:
        raise HTTPException(
            status_code=500,
            detail=f"缺少依赖库: {e}。请安装: pip install PyMuPDF pdfplumber",
        )
    except Exception as e:
        logger.exception("文件分析失败")
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


# ============================================================
# 启动入口
# ============================================================

if __name__ == "__main__":
    import uvicorn

    config = get_config()
    logger.info("启动年报分析智能体服务...")
    logger.info("文本模型: %s", config.text_model)
    logger.info("视觉模型: %s", config.vision_model)
    logger.info("监听地址: %s:%d", config.host, config.port)

    uvicorn.run(
        "app.main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level="info",
    )
