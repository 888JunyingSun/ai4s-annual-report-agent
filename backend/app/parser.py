"""
文件解析模块
支持 PDF 文本提取和图片 OCR
"""

import base64
import io
import logging
from typing import Any

logger = logging.getLogger(__name__)


class FileParser:
    """文件解析器，支持 PDF 和图片"""

    @staticmethod
    async def parse_pdf(file_bytes: bytes) -> str:
        """
        解析 PDF 文件，提取文字内容

        优先使用 PyMuPDF (fitz)，降级使用 pdfplumber
        """
        text = ""

        # 尝试 PyMuPDF
        try:
            import fitz  # type: ignore

            doc = fitz.open(stream=file_bytes, filetype="pdf")
            logger.info("使用 PyMuPDF 解析 PDF，共 %d 页", doc.page_count)

            parts = []
            for page_num in range(doc.page_count):
                page = doc[page_num]

                # 方式1: get_text("text") — 保留阅读顺序
                page_text = page.get_text("text")
                if page_text and page_text.strip():
                    parts.append(f"--- 第 {page_num + 1} 页 ---\n{page_text.strip()}")

                # 方式2: get_text("blocks") — 补充提取，尤其对第一页顶部标题
                # blocks 按自然阅读顺序排列，能更好地捕获标题块
                if page_num == 0:
                    blocks = page.get_text("blocks")
                    # blocks 格式: (x0, y0, x1, y1, text, block_no, block_type)
                    # 按 y0 坐标排序（从上到下），取前 5 个块补充标题信息
                    blocks_sorted = sorted(blocks, key=lambda b: (b[1], b[0]))
                    header_texts = []
                    for blk in blocks_sorted[:5]:
                        blk_text = blk[4].strip() if len(blk) > 4 else ""
                        if blk_text:
                            header_texts.append(blk_text)
                    if header_texts:
                        header_block = "[PDF首页顶部文本块]\n" + "\n".join(header_texts)
                        # 确保首页顶部文本块在最前面
                        if parts:
                            parts[0] = header_block + "\n" + parts[0]
                        else:
                            parts.append(header_block)
                        logger.info(
                            "PDF首页顶部提取到 %d 个文本块",
                            len(header_texts),
                        )

            doc.close()

            if parts:
                text = "\n\n".join(parts)
                # 调试日志：打印前 300 个字符，方便检查公司名称是否提取到
                preview = text[:300].replace("\n", "\\n")
                logger.info("PDF extracted preview: %s", preview)
                logger.info("PyMuPDF 提取文字总长度: %d", len(text))
                return text
        except ImportError:
            logger.info("PyMuPDF 未安装，尝试 pdfplumber")
        except Exception as e:
            logger.warning("PyMuPDF 解析失败: %s", e)

        # 降级为 pdfplumber
        try:
            import pdfplumber  # type: ignore

            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                logger.info("使用 pdfplumber 解析 PDF，共 %d 页", len(pdf.pages))
                parts = []
                for i, page in enumerate(pdf.pages):
                    page_text = page.extract_text()
                    if page_text:
                        parts.append(f"--- 第 {i + 1} 页 ---\n{page_text}")

                if parts:
                    text = "\n\n".join(parts)
                    preview = text[:300].replace("\n", "\\n")
                    logger.info("PDF extracted preview: %s", preview)
                    logger.info("pdfplumber 提取文字总长度: %d", len(text))
                    return text
        except ImportError:
            logger.error("pdfplumber 也未安装，无法解析 PDF")
            raise ImportError(
                "请安装 PyMuPDF 或 pdfplumber: pip install PyMuPDF pdfplumber"
            )
        except Exception as e:
            logger.error("pdfplumber 解析失败: %s", e)
            raise

        if not text.strip():
            raise ValueError("PDF 文件中未提取到文字内容，可能是扫描版 PDF，请使用图片上传功能")

        return text

    @staticmethod
    def bytes_to_base64(file_bytes: bytes) -> str:
        """将文件字节转为 Base64 编码字符串"""
        return base64.b64encode(file_bytes).decode("utf-8")

    @staticmethod
    def get_mime_type(filename: str) -> str:
        """根据文件名推断 MIME 类型"""
        ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
        mime_map = {
            "png": "image/png",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "gif": "image/gif",
            "bmp": "image/bmp",
            "webp": "image/webp",
            "tiff": "image/tiff",
        }
        return mime_map.get(ext, "image/png")

    @staticmethod
    def is_pdf(filename: str) -> bool:
        return filename.lower().endswith(".pdf")

    @staticmethod
    def is_image(filename: str) -> bool:
        ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
        return ext in {"png", "jpg", "jpeg", "gif", "bmp", "webp", "tiff"}
