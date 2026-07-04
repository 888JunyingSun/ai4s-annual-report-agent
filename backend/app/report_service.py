"""
年报分析核心服务
编排 Agent 工作流：文本预处理 → 信息抽取 → 指标计算 → 风险分析 → 报告生成
"""

import json
import logging
import time
from typing import Any

from .config import get_config
from .deterministic_extractor import extract_financial_data as rule_extract_financial
from .deterministic_extractor import extract_company_info as rule_extract_company
from .finance_tools import FinancialCalculator, parse_chinese_amount
from .prompts import (
    COMPANY_INFO_PROMPT,
    FINAL_REPORT_PROMPT,
    FINANCIAL_DATA_PROMPT,
    MANAGEMENT_CHANGES_PROMPT,
    RISK_ANALYSIS_PROMPT,
    SYSTEM_PROMPT_ANALYST,
)
from .qwen_client import QwenClient

logger = logging.getLogger(__name__)

# 亿元转元的倍率
YI_TO_YUAN = 100_000_000  # 1亿 = 1e8 元


def _is_flat_financial_structure(raw: dict[str, Any]) -> bool:
    """检测是否为新的扁平财务数据结构"""
    flat_keys = [
        "revenue_current", "revenue_previous",
        "net_profit_current", "net_profit_previous",
        "total_assets", "total_liabilities", "total_equity",
        "gross_profit", "operating_cash_flow",
    ]
    return any(k in raw for k in flat_keys)


def _convert_flat_to_nested(flat: dict[str, Any]) -> dict[str, Any]:
    """
    将扁平财务数据结构（亿元单位）转换为内部嵌套结构（元单位）。

    扁平字段 → 嵌套路径（均为 current 期）：
      revenue_current      → data.operating_revenue.current
      revenue_previous     → data.operating_revenue.previous
      net_profit_current   → data.net_profit.current
      net_profit_previous  → data.net_profit.previous
      total_assets         → data.total_assets.current
      total_liabilities    → data.total_liabilities.current
      total_equity         → data.total_equity.current
      gross_profit         → data.gross_profit.current
      operating_cash_flow  → data.cash_flow_from_operations.current
    """
    def to_yuan(val: Any) -> float | None:
        """将亿元值转为元（乘以1e8）"""
        if val is None:
            return None
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val) * YI_TO_YUAN
        # 尝试解析字符串
        parsed = parse_chinese_amount(val)
        return parsed

    nested: dict[str, Any] = {
        "current_year": 2024,
        "previous_year": 2023,
        "data": {},
        "notes": flat.get("notes", None),
    }

    mapping: list[tuple[str, str, str]] = [
        # (flat_key, nested_data_key, period)
        ("revenue_current",      "operating_revenue",        "current"),
        ("revenue_previous",     "operating_revenue",        "previous"),
        ("net_profit_current",   "net_profit",               "current"),
        ("net_profit_previous",  "net_profit",               "previous"),
        ("total_assets",         "total_assets",             "current"),
        ("total_liabilities",    "total_liabilities",        "current"),
        ("total_equity",         "total_equity",             "current"),
        ("gross_profit",         "gross_profit",             "current"),
        ("operating_cash_flow",  "cash_flow_from_operations","current"),
    ]

    for flat_key, nested_key, period in mapping:
        val = to_yuan(flat.get(flat_key))
        if nested_key not in nested["data"]:
            nested["data"][nested_key] = {"current": None, "previous": None}
        nested["data"][nested_key][period] = val

    return nested


def _merge_financial_results(
    llm_result: dict[str, Any],
    rule_result: dict[str, float | None],
) -> dict[str, Any]:
    """
    合并 LLM 结果和规则抽取结果。
    优先使用 LLM 的值；LLM 为 null/缺失时，用规则结果补齐。
    """
    flat_keys = [
        "revenue_current", "revenue_previous",
        "net_profit_current", "net_profit_previous",
        "total_assets", "total_liabilities", "total_equity",
        "gross_profit", "operating_cash_flow",
    ]

    merged: dict[str, Any] = dict(llm_result)  # 复制 LLM 结果

    for key in flat_keys:
        llm_val = llm_result.get(key)
        rule_val = rule_result.get(key)
        # LLM 有有效值就优先用 LLM
        if llm_val is not None and llm_val != 0:
            merged[key] = llm_val
        elif rule_val is not None:
            # LLM 缺失，用规则结果补齐
            merged[key] = rule_val
            logger.info("字段 %s: LLM缺失，使用规则兜底值 %s", key, rule_val)
        else:
            merged[key] = None

    return merged


class ReportService:
    """年报分析报告服务，实现完整的 Agent 工作流"""

    def __init__(self) -> None:
        self.client = QwenClient()
        self.calculator = FinancialCalculator()

    async def analyze_text(self, text: str) -> dict[str, Any]:
        """分析年报文本，返回完整结构化结果"""
        workflow_steps: list[dict[str, Any]] = []
        start_time = time.time()

        # ================================================
        # 步骤 0: 文本预处理
        # ================================================
        step_start = time.time()
        cleaned_text = self._preprocess_text(text)
        text_length = len(cleaned_text)
        workflow_steps.append({
            "step": 0,
            "name": "文本预处理",
            "status": "completed",
            "message": f"完成文本清洗，有效字符数: {text_length}",
            "duration_ms": int((time.time() - step_start) * 1000),
        })
        logger.info("步骤0完成: 文本预处理，字符数=%d", text_length)

        # ================================================
        # 步骤 1: 公司基本信息抽取
        # ================================================
        step_start = time.time()
        company_info_raw = await self._extract_company_info(cleaned_text)
        # 用规则抽取结果补齐 LLM 缺失字段
        rule_company = rule_extract_company(cleaned_text)
        company_info = self._normalize_company_info(company_info_raw, rule_company)
        workflow_steps.append({
            "step": 1,
            "name": "公司信息抽取",
            "status": "completed",
            "message": f"成功提取公司信息: {company_info.get('company_name', '未知')}",
            "duration_ms": int((time.time() - step_start) * 1000),
        })
        logger.info("步骤1完成: 公司信息抽取 → %s", company_info.get("company_name"))

        # ================================================
        # 步骤 2: 财务数据抽取（LLM + 规则兜底）
        # ================================================
        step_start = time.time()
        financial_data_raw = await self._extract_financial_data(cleaned_text)
        financial_data = self._normalize_financial_data(financial_data_raw)
        data_count = len(financial_data.get("data", {}))
        filled_count = sum(
            1 for k, v in financial_data.get("data", {}).items()
            if isinstance(v, dict) and (v.get("current") is not None or v.get("previous") is not None)
        )
        workflow_steps.append({
            "step": 2,
            "name": "财务数据抽取",
            "status": "completed",
            "message": f"成功提取 {filled_count} 项财务数据（LLM + 规则兜底）",
            "duration_ms": int((time.time() - step_start) * 1000),
        })
        logger.info("步骤2完成: 财务数据抽取，%d项", filled_count)

        # ================================================
        # 步骤 3: 财务指标计算（纯 Python）
        # ================================================
        step_start = time.time()
        financial_ratios = self.calculator.compute_all(financial_data)
        roe_val = financial_ratios.get("profitability_ratios", {}).get("roe", {}).get("value")
        roe_str = f"{roe_val}%" if roe_val is not None else "数据不足"
        dar_val = financial_ratios.get("solvency_ratios", {}).get("debt_to_asset_ratio", {}).get("value")
        dar_str = f"{dar_val}%" if dar_val is not None else "数据不足"
        workflow_steps.append({
            "step": 3,
            "name": "财务指标计算",
            "status": "completed",
            "message": f"计算完成: ROE={roe_str}, 资产负债率={dar_str}",
            "duration_ms": int((time.time() - step_start) * 1000),
            "is_python_calculated": True,
        })
        logger.info("步骤3完成: 财务指标计算（Python本地计算）")

        # ================================================
        # 步骤 4: 管理层变动分析
        # ================================================
        step_start = time.time()
        management_changes_raw = await self._extract_management_changes(cleaned_text)
        management_changes = self._normalize_management_changes(management_changes_raw)
        workflow_steps.append({
            "step": 4,
            "name": "管理层变动分析",
            "status": "completed",
            "message": f"发现 {len(management_changes.get('changes', []))} 项管理层变动",
            "duration_ms": int((time.time() - step_start) * 1000),
        })
        logger.info("步骤4完成: 管理层变动分析")

        # ================================================
        # 步骤 5: 风险分析
        # ================================================
        step_start = time.time()
        risk_analysis_raw = await self._analyze_risks(cleaned_text)
        risk_analysis = self._normalize_risk_analysis(risk_analysis_raw)
        risk_items = risk_analysis.get("risks", [])
        workflow_steps.append({
            "step": 5,
            "name": "风险分析",
            "status": "completed",
            "message": f"识别出 {len(risk_items)} 项风险",
            "duration_ms": int((time.time() - step_start) * 1000),
        })
        logger.info("步骤5完成: 风险分析")

        # ================================================
        # 步骤 6: 风险评分
        # ================================================
        step_start = time.time()
        risk_score = self._calculate_risk_score(
            financial_ratios, risk_items, management_changes
        )
        workflow_steps.append({
            "step": 6,
            "name": "风险评分",
            "status": "completed",
            "message": f"综合风险评分: {risk_score.get('score')}/100 ({risk_score.get('grade')})",
            "duration_ms": int((time.time() - step_start) * 1000),
            "is_python_calculated": True,
        })
        logger.info("步骤6完成: 风险评分=%s", risk_score)

        # ================================================
        # 步骤 7: 生成最终报告
        # ================================================
        step_start = time.time()
        final_report = await self._generate_final_report(
            company_info=company_info,
            financial_data=financial_data,
            financial_ratios=financial_ratios,
            management_changes=management_changes,
            risk_analysis=risk_analysis,
            risk_score=risk_score,
        )
        workflow_steps.append({
            "step": 7,
            "name": "生成分析报告",
            "status": "completed",
            "message": f"报告生成完成，长度: {len(final_report)} 字符",
            "duration_ms": int((time.time() - step_start) * 1000),
        })
        logger.info("步骤7完成: 报告生成")

        # ================================================
        # 构建最终响应
        # ================================================
        total_duration_ms = int((time.time() - start_time) * 1000)

        # 生成图表数据
        chart_data = self._build_chart_data(financial_data, financial_ratios)

        # 提取扁平财务数据给前端（亿元单位，便于展示）
        flat_financial = self._build_flat_financial_for_frontend(financial_data)

        result = {
            "company_info": company_info,
            "financial_data": flat_financial,
            "financial_ratios": financial_ratios,
            "management_changes": management_changes,
            "risk_items": risk_items,
            "risk_score": risk_score,
            "final_report": final_report,
            "workflow_steps": workflow_steps,
            "chart_data": chart_data,
            "metadata": {
                "text_length": text_length,
                "total_duration_ms": total_duration_ms,
                "model": get_config().text_model,
                "analysis_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            },
        }

        return result

    async def analyze_file(self, extracted_text: str, filename: str) -> dict[str, Any]:
        """分析上传文件提取的文本"""
        result = await self.analyze_text(extracted_text)
        result["metadata"]["source_file"] = filename
        return result

    # ============================================================
    # 数据规范化方法
    # ============================================================

    @staticmethod
    def _is_missing(val: Any) -> bool:
        """判断一个值是否应被视为"缺失"（空字符串、N/A、未知等都算缺失）"""
        if val is None:
            return True
        if isinstance(val, str):
            stripped = val.strip()
            if not stripped:
                return True
            if stripped.lower() in ("n/a", "na", "none", "null", "无"):
                return True
            if stripped in ("未知", "未知公司", "未披露", "未提供", "不适用", "暂无"):
                return True
        return False

    @staticmethod
    def _normalize_company_info(
        raw: dict[str, Any],
        rule_info: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        确保公司信息字段完整，LLM 缺失时用规则抽取结果补齐。

        关键字段（company_name, report_year, main_business, industry）
        三层兜底：LLM → 规则抽取 → 硬编码默认值。
        空字符串、"N/A"、"未知"、"未披露" 等均视为缺失值。
        """
        if not raw or "error" in raw:
            raw = {}

        # ---- 关键字段：LLM 缺失 → 规则抽取补齐 ----
        critical_keys = ("company_name", "report_year", "main_business", "industry")
        if rule_info:
            for key in critical_keys:
                llm_val = raw.get(key)
                rule_val = rule_info.get(key)
                if ReportService._is_missing(llm_val) and not ReportService._is_missing(rule_val):
                    raw[key] = rule_val
                    logger.info(
                        "公司信息字段 %s: LLM返回缺失(%r)，使用规则兜底值 %s",
                        key, llm_val, rule_val,
                    )
                elif not ReportService._is_missing(llm_val):
                    logger.info("公司信息字段 %s: 使用LLM返回值 %s", key, llm_val)
                elif not ReportService._is_missing(rule_val):
                    raw[key] = rule_val
                    logger.info("公司信息字段 %s: LLM未返回，使用规则兜底值 %s", key, rule_val)

        # ---- 全字段默认值（第二层兜底：规则也缺失时的硬编码默认值） ----
        defaults = {
            "company_name": "未知公司",
            "stock_code": None,
            "stock_exchange": None,
            "industry": "未知行业",
            "fiscal_year": None,
            "report_year": None,
            "main_business": "未披露",
            "business_scope": None,
            "registered_address": None,
            "legal_representative": None,
            "board_secretary": None,
            "contact_phone": None,
            "website": None,
        }

        for key, default in defaults.items():
            if key not in raw or ReportService._is_missing(raw.get(key)):
                raw[key] = default

        # ---- 跨字段互补 ----
        # report_year 可从 fiscal_year 复制
        if ReportService._is_missing(raw.get("report_year")) and not ReportService._is_missing(raw.get("fiscal_year")):
            raw["report_year"] = raw["fiscal_year"]
        if ReportService._is_missing(raw.get("fiscal_year")) and not ReportService._is_missing(raw.get("report_year")):
            raw["fiscal_year"] = raw["report_year"]

        # main_business 可从 business_scope 复制
        if ReportService._is_missing(raw.get("main_business")) and not ReportService._is_missing(raw.get("business_scope")):
            raw["main_business"] = raw["business_scope"]
        if ReportService._is_missing(raw.get("business_scope")) and not ReportService._is_missing(raw.get("main_business")):
            raw["business_scope"] = raw["main_business"]

        # ---- 最终确保关键字段不为空 ----
        if ReportService._is_missing(raw.get("company_name")):
            raw["company_name"] = "未知公司"
        if ReportService._is_missing(raw.get("industry")):
            raw["industry"] = "未知行业"
        if ReportService._is_missing(raw.get("main_business")):
            raw["main_business"] = "未披露"
        if ReportService._is_missing(raw.get("business_scope")):
            raw["business_scope"] = raw.get("main_business", "未披露")

        return raw

    @staticmethod
    def _normalize_financial_data(raw: dict[str, Any]) -> dict[str, Any]:
        """
        确保财务数据结构完整。

        支持两种输入格式：
        1. 新的扁平结构（LLM 返回的 亿元 单位数据）→ 转换为嵌套结构并转为 元
        2. 旧的嵌套结构 → 保持现有逻辑
        """
        if not raw or "error" in raw:
            return {
                "current_year": None,
                "previous_year": None,
                "data": {},
                "notes": "数据抽取失败",
            }

        # 检测是否为新的扁平结构
        if _is_flat_financial_structure(raw):
            logger.info("检测到扁平财务数据结构，转换为嵌套结构（亿元→元）")
            nested = _convert_flat_to_nested(raw)
            raw = nested

        # 确保 data 字段存在
        if "data" not in raw:
            raw["data"] = {}

        # 必需字段列表
        required_fields = [
            "total_assets",
            "total_liabilities",
            "current_assets",
            "current_liabilities",
            "inventory",
            "accounts_receivable",
            "total_equity",
            "operating_revenue",
            "operating_cost",
            "net_profit",
            "gross_profit",
            "operating_profit",
            "cash_flow_from_operations",
            "rd_expense",
            "eps",
            "total_shares",
            "quick_assets",
        ]

        # 确保每个字段都有 current/previous 结构
        for field in required_fields:
            if field not in raw["data"]:
                raw["data"][field] = {"current": None, "previous": None}
            elif not isinstance(raw["data"][field], dict):
                val = raw["data"][field]
                raw["data"][field] = {"current": val, "previous": None}
            else:
                if "current" not in raw["data"][field]:
                    raw["data"][field]["current"] = None
                if "previous" not in raw["data"][field]:
                    raw["data"][field]["previous"] = None

        # 将字符串数字解析为纯数字
        for field in required_fields:
            for period in ("current", "previous"):
                val = raw["data"][field].get(period)
                if isinstance(val, str):
                    parsed = parse_chinese_amount(val)
                    if parsed is not None:
                        raw["data"][field][period] = parsed

        # 确保 current_year 和 previous_year
        if "current_year" not in raw or raw["current_year"] is None:
            raw["current_year"] = 2024
        if "previous_year" not in raw or raw["previous_year"] is None:
            raw["previous_year"] = 2023

        if "notes" not in raw:
            raw["notes"] = None

        return raw

    @staticmethod
    def _normalize_management_changes(raw: dict[str, Any]) -> dict[str, Any]:
        """确保管理层变动数据结构完整"""
        if not raw or "error" in raw:
            return {
                "changes": [],
                "board_composition": {
                    "total_directors": None,
                    "independent_directors": None,
                    "female_directors": None,
                    "average_age": None,
                },
                "summary": "管理层变动数据提取失败",
            }

        if "changes" not in raw or not isinstance(raw["changes"], list):
            raw["changes"] = []

        if "board_composition" not in raw:
            raw["board_composition"] = {
                "total_directors": None,
                "independent_directors": None,
                "female_directors": None,
                "average_age": None,
            }

        if "summary" not in raw or not raw["summary"]:
            if len(raw.get("changes", [])) == 0:
                raw["summary"] = "报告期内管理层保持稳定，未发生重大变动"
            else:
                raw["summary"] = "报告期内存在管理层变动"

        return raw

    @staticmethod
    def _normalize_risk_analysis(raw: dict[str, Any]) -> dict[str, Any]:
        """确保风险分析数据结构完整"""
        if not raw or "error" in raw:
            return {
                "risks": [],
                "overall_assessment": "风险分析数据提取失败",
            }

        if "risks" not in raw or not isinstance(raw["risks"], list):
            raw["risks"] = []

        if "overall_assessment" not in raw or not raw["overall_assessment"]:
            raw["overall_assessment"] = "暂无风险评估数据"

        # 标准化每个风险项
        for risk in raw["risks"]:
            if not isinstance(risk, dict):
                continue
            if "category" not in risk:
                risk["category"] = "未分类"
            if "description" not in risk:
                risk["description"] = "无描述"
            if "severity" not in risk:
                risk["severity"] = "中"
            if "source_quote" not in risk:
                risk["source_quote"] = "年报中未明确提及"
            if "mitigation" not in risk:
                risk["mitigation"] = "未披露具体应对措施"

        return raw

    # ============================================================
    # 私有方法：各步骤实现
    # ============================================================

    @staticmethod
    def _preprocess_text(text: str) -> str:
        """文本预处理：清理空白、截断过长文本"""
        lines = text.split("\n")
        cleaned_lines = []
        prev_empty = False
        for line in lines:
            stripped = line.strip()
            if stripped:
                cleaned_lines.append(stripped)
                prev_empty = False
            elif not prev_empty:
                cleaned_lines.append("")
                prev_empty = True
        cleaned = "\n".join(cleaned_lines).strip()

        # 限制文本长度
        max_chars = 30000
        if len(cleaned) > max_chars:
            logger.warning("文本过长(%d字符)，截断到%d字符", len(cleaned), max_chars)
            cleaned = cleaned[:max_chars] + "\n\n[文本过长已截断...]"

        return cleaned

    async def _extract_company_info(self, text: str) -> dict[str, Any]:
        """抽取公司基本信息"""
        try:
            result = self.client.chat_structured(
                system_prompt=SYSTEM_PROMPT_ANALYST,
                user_message=COMPANY_INFO_PROMPT.format(text=text),
                temperature=0.1,
                max_tokens=2048,
            )
            return result
        except Exception as e:
            logger.error("公司信息抽取失败: %s", e)
            return {"error": str(e), "company_name": "抽取失败"}

    async def _extract_financial_data(self, text: str) -> dict[str, Any]:
        """
        抽取核心财务数据。
        优先使用 LLM 结果；LLM 缺失字段用规则兜底补齐。
        """
        llm_result: dict[str, Any] = {}
        try:
            llm_result = self.client.chat_structured(
                system_prompt=SYSTEM_PROMPT_ANALYST,
                user_message=FINANCIAL_DATA_PROMPT.format(text=text),
                temperature=0.1,
                max_tokens=4096,
            )
        except Exception as e:
            logger.error("LLM 财务数据抽取失败: %s，将完全依赖规则兜底", e)
            llm_result = {"error": str(e)}

        # 运行规则兜底抽取
        try:
            rule_result = rule_extract_financial(text)
        except Exception as e:
            logger.error("规则兜底抽取失败: %s", e)
            rule_result = {}

        # 合并：LLM 优先，规则补齐
        if _is_flat_financial_structure(llm_result):
            merged = _merge_financial_results(llm_result, rule_result)
            logger.info(
                "财务数据合并完成: LLM贡献 %d 项, 规则补齐 %d 项",
                sum(1 for k in merged if llm_result.get(k) is not None and k != "error"),
                sum(1 for k in merged if llm_result.get(k) is None and merged.get(k) is not None),
            )
            return merged
        else:
            # LLM 返回的不是扁平结构（可能是错误或旧格式），直接用规则结果
            logger.warning("LLM 未返回扁平结构，使用纯规则抽取结果")
            return rule_result

    async def _extract_management_changes(self, text: str) -> dict[str, Any]:
        """抽取管理层变动信息"""
        try:
            result = self.client.chat_structured(
                system_prompt=SYSTEM_PROMPT_ANALYST,
                user_message=MANAGEMENT_CHANGES_PROMPT.format(text=text),
                temperature=0.1,
                max_tokens=2048,
            )
            return result
        except Exception as e:
            logger.error("管理层变动分析失败: %s", e)
            return {"changes": [], "summary": "分析失败: " + str(e)}

    async def _analyze_risks(self, text: str) -> dict[str, Any]:
        """分析风险"""
        try:
            result = self.client.chat_structured(
                system_prompt=SYSTEM_PROMPT_ANALYST,
                user_message=RISK_ANALYSIS_PROMPT.format(text=text),
                temperature=0.1,
                max_tokens=3072,
            )
            return result
        except Exception as e:
            logger.error("风险分析失败: %s", e)
            return {"risks": [], "overall_assessment": "分析失败: " + str(e)}

    def _calculate_risk_score(
        self,
        financial_ratios: dict[str, Any],
        risk_items: list[dict[str, Any]],
        management_changes: dict[str, Any],
    ) -> dict[str, Any]:
        """综合计算风险评分，纯 Python 实现"""
        score = 30.0
        factors = []

        # ---- 财务健康度贡献 ----
        health_score_val = (
            financial_ratios.get("health_score", {}).get("score", 50)
        )
        health_contribution = round((100 - health_score_val) * 0.4, 1)
        score += health_contribution
        factors.append({
            "factor": "财务健康度",
            "contribution": health_contribution,
            "detail": f"财务健康评分 {health_score_val}/100，正向贡献 {round(40 - health_contribution, 1)}",
        })

        # ---- 风险项数量贡献 ----
        high_severity = sum(1 for r in risk_items if r.get("severity") == "高")
        medium_severity = sum(1 for r in risk_items if r.get("severity") == "中")
        risk_count_score = high_severity * 15 + medium_severity * 8
        score += risk_count_score
        factors.append({
            "factor": "风险项目",
            "contribution": risk_count_score,
            "detail": f"高风险 {high_severity} 项，中风险 {medium_severity} 项",
        })

        # ---- 管理层稳定性贡献 ----
        changes_count = len(management_changes.get("changes", []))
        if changes_count >= 5:
            mgmt_score = 15
            mgmt_detail = f"管理层变动频繁（{changes_count}人次），增加风险"
        elif changes_count >= 3:
            mgmt_score = 8
            mgmt_detail = f"管理层有一定变动（{changes_count}人次）"
        elif changes_count >= 1:
            mgmt_score = 3
            mgmt_detail = f"管理层有少量变动（{changes_count}人次）"
        else:
            mgmt_score = 0
            mgmt_detail = "管理层稳定，无重大变动"
        score += mgmt_score
        factors.append({
            "factor": "管理层稳定性",
            "contribution": mgmt_score,
            "detail": mgmt_detail,
        })

        # ---- 负债水平贡献 ----
        dar = (
            financial_ratios.get("solvency_ratios", {})
            .get("debt_to_asset_ratio", {})
            .get("value")
        )
        if dar is not None:
            if dar > 80:
                debt_score = 15
            elif dar > 60:
                debt_score = 8
            elif dar > 40:
                debt_score = 3
            else:
                debt_score = 0
            score += debt_score
            factors.append({
                "factor": "资产负债水平",
                "contribution": debt_score,
                "detail": f"资产负债率 {dar}%",
            })

        score = max(0, min(100, score))

        if score >= 80:
            grade = "极高风险"
        elif score >= 60:
            grade = "高风险"
        elif score >= 40:
            grade = "中等风险"
        elif score >= 20:
            grade = "较低风险"
        else:
            grade = "低风险"

        return {
            "score": round(score, 1),
            "grade": grade,
            "factors": factors,
            "health_score_from_finance": health_score_val,
        }

    async def _generate_final_report(
        self,
        company_info: dict[str, Any],
        financial_data: dict[str, Any],
        financial_ratios: dict[str, Any],
        management_changes: dict[str, Any],
        risk_analysis: dict[str, Any],
        risk_score: dict[str, Any],
    ) -> str:
        """
        调用 LLM 生成最终分析报告。
        返回纯文本 Markdown 字符串（不是 JSON）。
        如果模型返回了 JSON 包装，自动提取 report/final_report 字段。
        """
        try:
            # 构建简化的上下文（避免 JSON 太长导致模型输出 JSON 包装）
            company_name = company_info.get("company_name", "未知公司")
            industry = company_info.get("industry", "未知行业")
            main_business = company_info.get("main_business", "未披露")
            report_year = company_info.get("report_year") or company_info.get("fiscal_year") or "未知"

            # 简化财务数据摘要（亿元单位）
            fd = financial_data.get("data", {})
            def get_yi(key: str, period: str = "current") -> float | None:
                item = fd.get(key, {})
                if isinstance(item, dict):
                    val = item.get(period)
                else:
                    val = item
                if val is not None:
                    return round(val / YI_TO_YUAN, 2)
                return None

            fin_summary_lines = []
            rev_c = get_yi("operating_revenue", "current")
            rev_p = get_yi("operating_revenue", "previous")
            np_c = get_yi("net_profit", "current")
            np_p = get_yi("net_profit", "previous")
            ta = get_yi("total_assets")
            tl = get_yi("total_liabilities")
            te = get_yi("total_equity")

            if rev_c is not None:
                fin_summary_lines.append(f"- 营业收入: {rev_c}亿元")
            if rev_p is not None:
                fin_summary_lines.append(f"- 上年营业收入: {rev_p}亿元")
            if np_c is not None:
                fin_summary_lines.append(f"- 净利润: {np_c}亿元")
            if np_p is not None:
                fin_summary_lines.append(f"- 上年净利润: {np_p}亿元")
            if ta is not None:
                fin_summary_lines.append(f"- 总资产: {ta}亿元")
            if tl is not None:
                fin_summary_lines.append(f"- 总负债: {tl}亿元")
            if te is not None:
                fin_summary_lines.append(f"- 所有者权益: {te}亿元")

            fin_summary = "\n".join(fin_summary_lines) if fin_summary_lines else "数据不足"

            # 简化财务指标
            ratios_summary = json.dumps({
                "资产负债率": financial_ratios.get("solvency_ratios", {}).get("debt_to_asset_ratio", {}).get("value"),
                "净利率": financial_ratios.get("profitability_ratios", {}).get("net_margin", {}).get("value"),
                "毛利率": financial_ratios.get("profitability_ratios", {}).get("gross_margin", {}).get("value"),
                "营收增长率": financial_ratios.get("growth_rates", {}).get("revenue_growth", {}).get("value"),
                "净利润增长率": financial_ratios.get("growth_rates", {}).get("net_profit_growth", {}).get("value"),
                "资产周转率": financial_ratios.get("operational_ratios", {}).get("asset_turnover", {}).get("value"),
                "权益乘数": financial_ratios.get("solvency_ratios", {}).get("equity_multiplier", {}).get("value"),
                "ROE": financial_ratios.get("profitability_ratios", {}).get("roe", {}).get("value"),
            }, ensure_ascii=False)

            # 风险摘要
            risk_items = risk_analysis.get("risks", [])
            risk_summary = "\n".join(
                f"- {r.get('category', '未知')}（{r.get('severity', '中')}）: {r.get('description', '')[:80]}"
                for r in risk_items[:5]
            ) if risk_items else "未发现明显风险"

            # 管理层变动摘要
            mgmt_summary = management_changes.get("summary", "管理层稳定")

            rs = risk_score
            risk_score_text = f"评分: {rs.get('score', 'N/A')}/100, 等级: {rs.get('grade', 'N/A')}"

            prompt = FINAL_REPORT_PROMPT.format(
                company_info=json.dumps({
                    "company_name": company_name,
                    "industry": industry,
                    "main_business": main_business,
                    "report_year": report_year,
                }, ensure_ascii=False, indent=2),
                financial_data=fin_summary,
                financial_ratios=ratios_summary,
                management_changes=mgmt_summary,
                risk_analysis=risk_summary,
                risk_score=risk_score_text,
            )

            report = self.client.chat(
                system_prompt=SYSTEM_PROMPT_ANALYST,
                user_message=prompt,
                temperature=0.3,
                max_tokens=4096,
            )

            # ---- 检测并解包 JSON 包装 ----
            report = self._unwrap_report(report)

            return report
        except Exception as e:
            logger.error("最终报告生成失败: %s", e)
            return f"## 报告生成失败\n\n错误信息: {e}"

    @staticmethod
    def _unwrap_report(raw: str) -> str:
        """
        如果模型返回的是 JSON 包装（如 {"report": "...", "company_name": "..."}），
        提取其中的 report/final_report 字段作为纯文本。

        如果不是 JSON，直接返回原字符串。
        """
        if not raw or not raw.strip():
            return "（报告生成失败：模型返回为空）"

        stripped = raw.strip()

        # 快速检测：如果不是以 { 开头，很可能已经是纯文本
        if not stripped.startswith("{"):
            return stripped

        # 尝试解析 JSON
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                # 提取 report 或 final_report 字段
                report_text = obj.get("report") or obj.get("final_report") or obj.get("content")
                if report_text and isinstance(report_text, str) and len(report_text) > 50:
                    logger.info("从 JSON 包装中提取了 report 字段，长度=%d", len(report_text))
                    return report_text
                # 如果 report 字段太短或不存在，检查是否有其他有用文本
                # 可能整个 JSON 只有少量字段，返回其字符串表示不合适
                logger.warning("JSON 中未找到有效的 report/final_report 字段")
        except (json.JSONDecodeError, TypeError):
            pass

        # 尝试用正则从类似 JSON 的文本中提取 report 字段
        import re
        for key in ("report", "final_report"):
            # 匹配 "report": "..." 或 "report":"..."
            m = re.search(r'"' + key + r'"\s*:\s*"((?:[^"\\]|\\.)*)"', stripped)
            if m:
                # 解码转义字符
                content = m.group(1)
                content = content.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"')
                content = content.replace('\\\\', '\\')
                if len(content) > 50:
                    logger.info("通过正则从 JSON 中提取了 %s 字段，长度=%d", key, len(content))
                    return content

        # 最后的兜底：如果看起来确实像 JSON，尝试把整个 JSON 美化显示
        # 但这种情况不应该发生——应该是纯文本报告
        logger.warning("无法从返回内容中提取报告文本，返回原始内容前1000字符")
        if len(stripped) > 50 and stripped.startswith("{"):
            # 返回一个友好的错误信息
            return (
                "## 报告解析异常\n\n"
                "模型返回了非预期的 JSON 格式，未能自动提取报告内容。\n\n"
                "这通常是模型配置问题，请检查模型版本或联系管理员。\n\n"
                f"原始返回内容前 500 字符:\n```\n{stripped[:500]}\n```"
            )

        return stripped

    @staticmethod
    def _build_flat_financial_for_frontend(
        financial_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        从内部嵌套结构（元单位）构建前端友好的扁平结构（亿元单位）。
        """
        d = financial_data.get("data", {})

        def get_yi(key: str, period: str) -> float | None:
            item = d.get(key, {})
            if isinstance(item, dict):
                val = item.get(period)
            else:
                val = item
            if val is None:
                return None
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                return round(float(val) / YI_TO_YUAN, 4)
            parsed = parse_chinese_amount(val)
            if parsed is not None:
                return round(parsed / YI_TO_YUAN, 4)
            return None

        return {
            "revenue_current": get_yi("operating_revenue", "current"),
            "revenue_previous": get_yi("operating_revenue", "previous"),
            "net_profit_current": get_yi("net_profit", "current"),
            "net_profit_previous": get_yi("net_profit", "previous"),
            "total_assets": get_yi("total_assets", "current"),
            "total_liabilities": get_yi("total_liabilities", "current"),
            "total_equity": get_yi("total_equity", "current"),
            "gross_profit": get_yi("gross_profit", "current"),
            "operating_cash_flow": get_yi("cash_flow_from_operations", "current"),
            "current_year": financial_data.get("current_year"),
            "previous_year": financial_data.get("previous_year"),
        }

    @staticmethod
    def _build_chart_data(
        financial_data: dict[str, Any],
        financial_ratios: dict[str, Any],
    ) -> dict[str, Any]:
        """构建前端图表所需的数据，缺失值用 null 表示"""
        d = financial_data.get("data", {})

        def get_yi(key: str, period: str) -> float | None:
            """读取嵌套数据并转为亿元"""
            item = d.get(key, {})
            if isinstance(item, dict):
                val = item.get(period)
            else:
                val = item
            if val is None:
                return None
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                return round(float(val) / YI_TO_YUAN, 4)
            parsed = parse_chinese_amount(val)
            if parsed is not None:
                return round(parsed / YI_TO_YUAN, 4)
            return None

        def has_any(*values: float | None) -> bool:
            return any(v is not None for v in values)

        # ---- 关键指标对比数据（亿元） ----
        comp_current = [
            get_yi("total_assets", "current"),
            get_yi("total_liabilities", "current"),
            get_yi("operating_revenue", "current"),
            get_yi("net_profit", "current"),
            get_yi("cash_flow_from_operations", "current"),
        ]
        comp_previous = [
            get_yi("total_assets", "previous"),
            get_yi("total_liabilities", "previous"),
            get_yi("operating_revenue", "previous"),
            get_yi("net_profit", "previous"),
            get_yi("cash_flow_from_operations", "previous"),
        ]
        comparison = {
            "labels": ["总资产", "总负债", "营业收入", "净利润", "经营现金流"],
            "current": comp_current,
            "previous": comp_previous,
            "has_data": has_any(*comp_current, *comp_previous),
        }

        # ---- 盈利能力指标 ----
        profitability = financial_ratios.get("profitability_ratios", {})
        profit_current = [
            profitability.get("gross_margin", {}).get("value"),
            profitability.get("net_margin", {}).get("value"),
            profitability.get("operating_margin", {}).get("value"),
            profitability.get("roe", {}).get("value"),
            profitability.get("roa", {}).get("value"),
        ]
        profit_previous = [
            profitability.get("gross_margin", {}).get("previous"),
            profitability.get("net_margin", {}).get("previous"),
            profitability.get("operating_margin", {}).get("previous"),
            profitability.get("roe", {}).get("previous"),
            profitability.get("roa", {}).get("previous"),
        ]
        profit_chart = {
            "labels": ["毛利率", "净利率", "营业利润率", "ROE", "ROA"],
            "current": profit_current,
            "previous": profit_previous,
            "has_data": has_any(*profit_current, *profit_previous),
        }

        # ---- 增长率 ----
        growth = financial_ratios.get("growth_rates", {})
        growth_values = [
            growth.get("revenue_growth", {}).get("value"),
            growth.get("net_profit_growth", {}).get("value"),
            growth.get("total_asset_growth", {}).get("value"),
            growth.get("equity_growth", {}).get("value"),
        ]
        growth_chart = {
            "labels": ["营收增长率", "净利润增长率", "总资产增长率", "权益增长率"],
            "values": growth_values,
            "has_data": has_any(*growth_values),
        }

        # ---- 健康评分 ----
        health_score = financial_ratios.get("health_score", {})

        return {
            "comparison": comparison,
            "profitability": profit_chart,
            "growth": growth_chart,
            "risk_score": health_score.get("score"),
            "risk_grade": health_score.get("grade"),
            "has_any_chart_data": (
                comparison["has_data"]
                or profit_chart["has_data"]
                or growth_chart["has_data"]
            ),
        }
