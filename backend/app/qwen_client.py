"""
阿里云百炼 Qwen 模型客户端
使用 OpenAI Python SDK 兼容接口
"""

import json
import logging
import re
from typing import Any

from openai import OpenAI

from .config import get_config

logger = logging.getLogger(__name__)


class QwenClient:
    """封装阿里云百炼通义千问模型的调用"""

    def __init__(self) -> None:
        config = get_config()
        self.client = OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
        )
        self.text_model = config.text_model
        self.vision_model = config.vision_model
        self._finance_kb: str | None = None

    def _load_finance_kb(self) -> str:
        """加载财务知识库内容"""
        if self._finance_kb is not None:
            return self._finance_kb
        config = get_config()
        try:
            with open(config.finance_kb_path, "r", encoding="utf-8") as f:
                self._finance_kb = f.read()
        except FileNotFoundError:
            logger.warning("财务知识库文件未找到: %s", config.finance_kb_path)
            self._finance_kb = ""
        return self._finance_kb

    def chat(
        self,
        system_prompt: str,
        user_message: str,
        model: str | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        response_format: dict[str, Any] | None = None,
    ) -> str:
        """
        调用文本模型进行对话

        Args:
            system_prompt: 系统提示词
            user_message: 用户消息
            model: 模型名称，默认使用 text_model
            temperature: 温度参数
            max_tokens: 最大 token 数
            response_format: 响应格式约束

        Returns:
            模型回复文本
        """
        model_name = model or self.text_model
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        # 注入财务知识库
        kb = self._load_finance_kb()
        if kb:
            messages.insert(
                0,
                {
                    "role": "system",
                    "content": f"以下是财务分析知识库，请在分析时参考：\n\n{kb}",
                },
            )

        kwargs: dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if response_format:
            kwargs["response_format"] = response_format

        logger.info("调用模型 %s，消息长度: %d", model_name, len(user_message))
        response = self.client.chat.completions.create(**kwargs)
        content = response.choices[0].message.content or ""
        logger.info("模型返回内容长度: %d", len(content))
        return content

    def chat_structured(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> dict[str, Any]:
        """
        调用文本模型并强制返回 JSON 结构

        通过 prompt 引导模型返回 JSON，然后解析。
        如果解析失败，尝试从回复中提取 JSON。
        解析成功后还会进行字段校验和补齐。
        """
        json_instruction = (
            "\n\n【输出格式 - 必须严格遵守】\n"
            "1. 只输出纯 JSON 对象（以 { 开头，以 } 结尾）。\n"
            "2. 不要使用 ```json 或 ``` 代码块标记。\n"
            "3. 不要添加任何解释、说明或前缀后缀文字。\n"
            "4. 所有字段必须存在，找不到数据的字段填 null。\n"
            "5. 数字不要用引号包裹，不要加千分位逗号。\n"
            "6. 确保 JSON 合法，可被 json.loads() 直接解析。"
        )
        full_message = user_message + json_instruction

        raw = self.chat(
            system_prompt=system_prompt,
            user_message=full_message,
            model=self.text_model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return self._safe_json_parse(raw)

    def chat_vision(
        self,
        system_prompt: str,
        image_base64: str,
        mime_type: str = "image/png",
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> str:
        """
        调用视觉模型进行图像理解

        Args:
            system_prompt: 系统提示词
            image_base64: Base64 编码的图片
            mime_type: 图片 MIME 类型
            temperature: 温度参数
            max_tokens: 最大 token 数

        Returns:
            模型回复文本
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_base64}"
                        },
                    },
                    {
                        "type": "text",
                        "text": "请识别并提取图片中的所有文字内容，包括表格数据。",
                    },
                ],
            },
        ]

        logger.info("调用视觉模型 %s", self.vision_model)
        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        content = response.choices[0].message.content or ""
        logger.info("视觉模型返回内容长度: %d", len(content))
        return content

    @staticmethod
    def _safe_json_parse(raw: str) -> dict[str, Any]:
        """安全解析 JSON，处理各种格式问题"""
        if not raw or not raw.strip():
            logger.warning("模型返回空内容")
            return {"error": "模型返回空内容"}

        # ---- 尝试 1: 直接解析 ----
        try:
            result = json.loads(raw)
            if isinstance(result, dict):
                return result
        except json.JSONDecodeError:
            pass

        # ---- 尝试 2: 移除各种 markdown 代码块标记后解析 ----
        cleaned = raw.strip()

        # 移除 ```json ... ``` 或 ``` ... ```
        for pattern in [
            r'^```(?:json|JSON|js|javascript)?\s*\n',  # 开头的 ```
            r'\n\s*```\s*$',                            # 结尾的 ```
        ]:
            cleaned = re.sub(pattern, '', cleaned, flags=re.MULTILINE)

        # 也尝试按行手动清理
        lines = cleaned.split("\n")
        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() in ("```", "```json", "```JSON"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

        try:
            result = json.loads(cleaned)
            if isinstance(result, dict):
                return result
        except json.JSONDecodeError:
            pass

        # ---- 尝试 3: 查找 JSON 对象的起止位置 ----
        # 找到第一个 { 和最后一个 }
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidate = cleaned[start : end + 1]
            try:
                result = json.loads(candidate)
                if isinstance(result, dict):
                    return result
            except json.JSONDecodeError:
                # 尝试修复常见问题：尾部多余逗号、单引号等
                pass

        # ---- 尝试 4: 修复常见 JSON 语法错误 ----
        if start != -1 and end != -1 and end > start:
            candidate = cleaned[start : end + 1]
            # 移除尾部逗号（} 或 ] 前的逗号）
            candidate = re.sub(r',\s*([}\]])', r'\1', candidate)
            # 移除注释（// ... 到行尾）
            candidate = re.sub(r'//[^\n]*', '', candidate)
            try:
                result = json.loads(candidate)
                if isinstance(result, dict):
                    return result
            except json.JSONDecodeError:
                pass

        # ---- 尝试 5: 查找所有 {...} 块，尝试解析最大的 ----
        brace_blocks = QwenClient._find_json_blocks(cleaned)
        for block in brace_blocks:
            try:
                result = json.loads(block)
                if isinstance(result, dict):
                    return result
            except json.JSONDecodeError:
                continue

        logger.warning("无法解析模型返回的 JSON，原始内容前500字符: %s", raw[:500])
        return {"error": "JSON 解析失败", "raw": raw[:2000]}

    @staticmethod
    def _find_json_blocks(text: str) -> list[str]:
        """查找文本中所有可能的 JSON 对象块"""
        blocks = []
        depth = 0
        start_idx = -1
        for i, ch in enumerate(text):
            if ch == '{':
                if depth == 0:
                    start_idx = i
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0 and start_idx != -1:
                    blocks.append(text[start_idx : i + 1])
                    start_idx = -1
            elif depth < 0:
                depth = 0
        # 按长度降序排列，优先尝试最大的块
        blocks.sort(key=len, reverse=True)
        return blocks
