"""
应用配置模块
所有配置从环境变量读取，不写死任何敏感信息。
"""

import os
from dataclasses import dataclass, field


@dataclass
class Config:
    """全局配置，从环境变量加载"""

    # 阿里云百炼 API 配置（必填）
    api_key: str = field(
        default_factory=lambda: os.getenv("DASHSCOPE_API_KEY", "")
    )
    base_url: str = field(
        default_factory=lambda: os.getenv(
            "DASHSCOPE_BASE_URL",
            "https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
    )

    # 模型配置
    text_model: str = field(
        default_factory=lambda: os.getenv("TEXT_MODEL", "qwen-plus")
    )
    vision_model: str = field(
        default_factory=lambda: os.getenv("VISION_MODEL", "qwen3-vl-plus")
    )

    # 服务配置
    host: str = field(
        default_factory=lambda: os.getenv("HOST", "0.0.0.0")
    )
    port: int = field(
        default_factory=lambda: int(os.getenv("PORT", "8000"))
    )
    debug: bool = field(
        default_factory=lambda: os.getenv("DEBUG", "false").lower() == "true"
    )

    # 文件上传配置
    max_upload_size_mb: int = field(
        default_factory=lambda: int(os.getenv("MAX_UPLOAD_SIZE_MB", "20"))
    )

    # 知识库路径
    finance_kb_path: str = field(
        default_factory=lambda: os.getenv(
            "FINANCE_KB_PATH",
            os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "finance_kb.md"),
        )
    )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def validate(self) -> None:
        """校验必填配置项"""
        if not self.api_key:
            raise ValueError(
                "DASHSCOPE_API_KEY 环境变量未设置。"
                "请在 .env 文件中设置或通过环境变量导出。"
            )


# 全局单例
_config: Config | None = None


def get_config() -> Config:
    """获取全局配置单例"""
    global _config
    if _config is None:
        _config = Config()
        _config.validate()
    return _config
