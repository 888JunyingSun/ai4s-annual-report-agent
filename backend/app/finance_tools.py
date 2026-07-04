"""
财务指标计算工具模块
提供纯 Python 实现的财务指标计算，不依赖大模型。
支持中文金额字符串解析（如：12.80亿元、112000万元）。
"""

import re
from typing import Any


# ============================================================
# 中文金额解析
# ============================================================

def parse_chinese_amount(val: Any) -> float | None:
    """
    解析中文金额字符串为纯数字（单位：元）

    支持的格式：
        - 纯数字字符串: "173026000000", "173,026,000,000"
        - 亿元: "12.80亿元", "1,730.26亿元", "1730.26亿元"
        - 万元: "112000万元", "11,200万元"
        - 直接数字 int/float
        - None → None

    返回：float 数值（单位：元），解析失败返回 None
    """
    if val is None:
        return None

    # 已经是数字类型
    if isinstance(val, (int, float)):
        if isinstance(val, bool):
            return None
        return float(val)

    # 转为字符串处理
    s = str(val).strip()
    if not s or s.lower() in ('null', 'none', 'n/a', 'na', '-', '--', '—'):
        return None

    # 移除千分位逗号和空格
    s_clean = s.replace(',', '').replace('，', '').replace(' ', '').replace('　', '')

    # 尝试匹配 "数字 + 亿" 的模式
    # 例如: "12.80亿", "1730.26亿元", "1,730.26亿元"
    yi_match = re.match(r'^([\d.]+)\s*亿(?:元)?$', s_clean)
    if yi_match:
        try:
            num = float(yi_match.group(1))
            return num * 1e8
        except (ValueError, OverflowError):
            return None

    # 尝试匹配 "数字 + 万" 的模式
    # 例如: "112000万", "112000万元", "11,200万元"
    wan_match = re.match(r'^([\d.]+)\s*万(?:元)?$', s_clean)
    if wan_match:
        try:
            num = float(wan_match.group(1))
            return num * 1e4
        except (ValueError, OverflowError):
            return None

    # 纯数字字符串
    try:
        return float(s_clean)
    except (ValueError, OverflowError):
        pass

    # 最后尝试提取数字部分（容错处理）
    num_match = re.search(r'[\d.]+', s_clean)
    if num_match:
        try:
            return float(num_match.group())
        except (ValueError, OverflowError):
            pass

    return None


# ============================================================
# 安全运算
# ============================================================

def safe_div(a: float | None, b: float | None) -> float | None:
    """安全除法，避免除以零和 None 值"""
    if a is None or b is None or b == 0:
        return None
    return round(a / b, 4)


def safe_pct(a: float | None, b: float | None) -> float | None:
    """安全百分比计算，返回百分比数值（如 50.0 表示 50%）"""
    result = safe_div(a, b)
    if result is None:
        return None
    return round(result * 100, 2)


def calc_growth(current: float | None, previous: float | None) -> float | None:
    """计算同比增长率 (%)"""
    if current is None or previous is None or previous == 0:
        return None
    return round((current - previous) / abs(previous) * 100, 2)


# ============================================================
# 财务计算器
# ============================================================

class FinancialCalculator:
    """财务指标计算器，纯 Python 实现，支持中文金额解析"""

    @staticmethod
    def compute_all(data: dict[str, Any]) -> dict[str, Any]:
        """基于提取的财务数据计算所有指标"""
        d = data.get("data", {})

        def get_val(key: str, period: str) -> float | None:
            """从嵌套数据中提取并解析数值"""
            item = d.get(key, {})
            if isinstance(item, dict):
                val = item.get(period)
            else:
                val = item
            return parse_chinese_amount(val)

        results: dict[str, Any] = {
            "liquidity_ratios": FinancialCalculator._liquidity_ratios(get_val),
            "solvency_ratios": FinancialCalculator._solvency_ratios(get_val),
            "profitability_ratios": FinancialCalculator._profitability_ratios(get_val),
            "growth_rates": FinancialCalculator._growth_rates(get_val),
            "operational_ratios": FinancialCalculator._operational_ratios(get_val),
            "dupont_analysis": FinancialCalculator._dupont_analysis(get_val),
        }

        # 添加综合评分
        results["health_score"] = FinancialCalculator._health_score(
            results, get_val
        )

        # 添加八大关键指标摘要（带解释）
        results["key_ratios"] = FinancialCalculator._key_ratios(results)

        return results

    @staticmethod
    def _liquidity_ratios(get_val) -> dict[str, Any]:
        """偿债能力-流动比率指标"""
        current_assets_c = get_val("current_assets", "current")
        current_liabilities_c = get_val("current_liabilities", "current")
        quick_assets_c = get_val("quick_assets", "current")

        # 速动资产 = 流动资产 - 存货 (若 quick_assets 未提供，则用此公式)
        quick_assets_calc = quick_assets_c
        if quick_assets_calc is None:
            inventory_c = get_val("inventory", "current")
            if current_assets_c is not None and inventory_c is not None:
                quick_assets_calc = current_assets_c - inventory_c

        return {
            "current_ratio": {
                "value": safe_div(current_assets_c, current_liabilities_c),
                "formula": "流动资产 / 流动负债",
                "benchmark": "通常 >2 为健康",
                "current": safe_div(current_assets_c, current_liabilities_c),
                "previous": safe_div(
                    get_val("current_assets", "previous"),
                    get_val("current_liabilities", "previous"),
                ),
            },
            "quick_ratio": {
                "value": safe_div(quick_assets_calc, current_liabilities_c),
                "formula": "速动资产 / 流动负债",
                "benchmark": "通常 >1 为健康",
                "current": safe_div(quick_assets_calc, current_liabilities_c),
                "previous": safe_div(
                    get_val("quick_assets", "previous") or (
                        (get_val("current_assets", "previous") or 0)
                        - (get_val("inventory", "previous") or 0)
                    ),
                    get_val("current_liabilities", "previous"),
                ),
            },
            "cash_ratio": {
                "value": safe_div(get_val("cash_flow_from_operations", "current"), current_liabilities_c),
                "formula": "经营活动现金流量 / 流动负债",
                "benchmark": "越高越好",
                "current": safe_div(get_val("cash_flow_from_operations", "current"), current_liabilities_c),
                "previous": safe_div(get_val("cash_flow_from_operations", "previous"), get_val("current_liabilities", "previous")),
            },
        }

    @staticmethod
    def _solvency_ratios(get_val) -> dict[str, Any]:
        """长期偿债能力指标"""
        total_liabilities_c = get_val("total_liabilities", "current")
        total_assets_c = get_val("total_assets", "current")
        total_equity_c = get_val("total_equity", "current")

        da_ratio = safe_pct(total_liabilities_c, total_assets_c)
        de_ratio = safe_pct(total_liabilities_c, total_equity_c)
        em_val = safe_div(total_assets_c, total_equity_c)

        return {
            "debt_to_asset_ratio": {
                "value": da_ratio,
                "formula": "总负债 / 总资产 × 100%",
                "benchmark": "通常 <60% 为安全，>80% 为高风险",
                "unit": "%",
                "current": da_ratio,
                "previous": safe_pct(
                    get_val("total_liabilities", "previous"),
                    get_val("total_assets", "previous"),
                ),
            },
            "debt_to_equity_ratio": {
                "value": de_ratio,
                "formula": "总负债 / 股东权益 × 100%",
                "benchmark": "通常 <100% 为健康",
                "unit": "%",
                "current": de_ratio,
                "previous": safe_pct(
                    get_val("total_liabilities", "previous"),
                    get_val("total_equity", "previous"),
                ),
            },
            "equity_multiplier": {
                "value": em_val,
                "formula": "总资产 / 股东权益",
                "benchmark": "反映财务杠杆水平，通常 1.5-2.5 为正常",
                "current": em_val,
                "previous": safe_div(
                    get_val("total_assets", "previous"),
                    get_val("total_equity", "previous"),
                ),
            },
        }

    @staticmethod
    def _profitability_ratios(get_val) -> dict[str, Any]:
        """盈利能力指标"""
        revenue_c = get_val("operating_revenue", "current")
        revenue_p = get_val("operating_revenue", "previous")
        net_profit_c = get_val("net_profit", "current")
        net_profit_p = get_val("net_profit", "previous")
        total_assets_c = get_val("total_assets", "current")
        total_assets_p = get_val("total_assets", "previous")
        total_equity_c = get_val("total_equity", "current")
        total_equity_p = get_val("total_equity", "previous")
        gross_profit_c = get_val("gross_profit", "current")
        operating_profit_c = get_val("operating_profit", "current")

        # 如果 gross_profit 未直接提供，尝试计算：营业收入 - 营业成本
        if gross_profit_c is None:
            operating_cost_c = get_val("operating_cost", "current")
            if revenue_c is not None and operating_cost_c is not None:
                gross_profit_c = revenue_c - operating_cost_c

        gross_margin_c = safe_pct(gross_profit_c, revenue_c)

        return {
            "gross_margin": {
                "value": gross_margin_c,
                "formula": "毛利润 / 营业收入 × 100%",
                "benchmark": "不同行业差异大，越高越好",
                "unit": "%",
                "current": gross_margin_c,
                "previous": safe_pct(
                    get_val("gross_profit", "previous"), revenue_p
                ),
            },
            "net_margin": {
                "value": safe_pct(net_profit_c, revenue_c),
                "formula": "净利润 / 营业收入 × 100%",
                "benchmark": "通常 >5% 为良好，>10% 为优秀",
                "unit": "%",
                "current": safe_pct(net_profit_c, revenue_c),
                "previous": safe_pct(net_profit_p, revenue_p),
            },
            "operating_margin": {
                "value": safe_pct(operating_profit_c, revenue_c),
                "formula": "营业利润 / 营业收入 × 100%",
                "benchmark": "越高越好",
                "unit": "%",
                "current": safe_pct(operating_profit_c, revenue_c),
                "previous": safe_pct(
                    get_val("operating_profit", "previous"), revenue_p
                ),
            },
            "roe": {
                "value": safe_pct(net_profit_c, total_equity_c),
                "formula": "净利润 / 所有者权益 × 100%",
                "benchmark": "通常 >10% 为优秀，>15% 为卓越",
                "unit": "%",
                "current": safe_pct(net_profit_c, total_equity_c),
                "previous": safe_pct(net_profit_p, total_equity_p),
            },
            "roa": {
                "value": safe_pct(net_profit_c, total_assets_c),
                "formula": "净利润 / 总资产 × 100%",
                "benchmark": "通常 >5% 为良好",
                "unit": "%",
                "current": safe_pct(net_profit_c, total_assets_c),
                "previous": safe_pct(net_profit_p, total_assets_p),
            },
            "eps": {
                "value": get_val("eps", "current"),
                "formula": "净利润 / 总股数",
                "benchmark": "越高越好",
                "current": get_val("eps", "current"),
                "previous": get_val("eps", "previous"),
            },
        }

    @staticmethod
    def _growth_rates(get_val) -> dict[str, Any]:
        """成长性指标"""
        r_c = get_val("operating_revenue", "current")
        r_p = get_val("operating_revenue", "previous")
        np_c = get_val("net_profit", "current")
        np_p = get_val("net_profit", "previous")
        ta_c = get_val("total_assets", "current")
        ta_p = get_val("total_assets", "previous")
        te_c = get_val("total_equity", "current")
        te_p = get_val("total_equity", "previous")

        rev_growth = calc_growth(r_c, r_p)
        np_growth = calc_growth(np_c, np_p)

        return {
            "revenue_growth": {
                "value": rev_growth,
                "formula": "(本年营收 - 上年营收) / |上年营收| × 100%",
                "benchmark": "通常 >10% 为高速增长",
                "unit": "%",
                "risk": _growth_risk_assessment(rev_growth, "营收"),
            },
            "net_profit_growth": {
                "value": np_growth,
                "formula": "(本年净利润 - 上年净利润) / |上年净利润| × 100%",
                "benchmark": "通常 >10% 为良好",
                "unit": "%",
                "risk": _growth_risk_assessment(np_growth, "净利润"),
            },
            "total_asset_growth": {
                "value": calc_growth(ta_c, ta_p),
                "formula": "(当期总资产 - 上期总资产) / |上期总资产| × 100%",
                "benchmark": "适度增长为佳，过快或过慢均需关注",
                "unit": "%",
            },
            "equity_growth": {
                "value": calc_growth(te_c, te_p),
                "formula": "(当期股东权益 - 上期股东权益) / |上期股东权益| × 100%",
                "benchmark": "反映内生增长能力，>5% 为健康",
                "unit": "%",
            },
        }

    @staticmethod
    def _operational_ratios(get_val) -> dict[str, Any]:
        """营运能力指标"""
        revenue_c = get_val("operating_revenue", "current")
        receivables_c = get_val("accounts_receivable", "current")
        inventory_c = get_val("inventory", "current")
        total_assets_c = get_val("total_assets", "current")

        at_val = safe_div(revenue_c, total_assets_c)

        return {
            "asset_turnover": {
                "value": at_val,
                "formula": "营业收入 / 总资产",
                "benchmark": "越高说明资产使用效率越高，通常 >0.5 为正常",
                "risk": _turnover_risk(at_val),
            },
            "receivables_turnover": {
                "value": safe_div(revenue_c, receivables_c),
                "formula": "营业收入 / 应收账款",
                "benchmark": "越高说明回款越快",
            },
            "inventory_turnover": {
                "value": safe_div(get_val("operating_cost", "current"), inventory_c),
                "formula": "营业成本 / 存货",
                "benchmark": "越高说明存货周转越快",
            },
        }

    @staticmethod
    def _dupont_analysis(get_val) -> dict[str, Any]:
        """杜邦分析：ROE = 净利率 × 资产周转率 × 权益乘数"""
        net_profit_c = get_val("net_profit", "current")
        revenue_c = get_val("operating_revenue", "current")
        total_assets_c = get_val("total_assets", "current")
        total_equity_c = get_val("total_equity", "current")

        net_margin = safe_div(net_profit_c, revenue_c)
        asset_turnover = safe_div(revenue_c, total_assets_c)
        equity_multiplier = safe_div(total_assets_c, total_equity_c)

        if net_margin is not None and asset_turnover is not None and equity_multiplier is not None:
            roe_dupont = round(net_margin * asset_turnover * equity_multiplier * 100, 2)
        else:
            roe_dupont = None

        nm_pct = round(net_margin * 100, 2) if net_margin is not None else None
        at_val = round(asset_turnover, 4) if asset_turnover is not None else None
        em_val = round(equity_multiplier, 4) if equity_multiplier is not None else None

        if nm_pct is not None and at_val is not None and em_val is not None and roe_dupont is not None:
            interpretation = (
                f"ROE = 净利率({nm_pct}%) "
                f"× 资产周转率({at_val}) "
                f"× 权益乘数({em_val}) "
                f"= {roe_dupont}%"
            )
        else:
            interpretation = "数据不足，无法完成杜邦分析"

        return {
            "net_margin": nm_pct,
            "asset_turnover": at_val,
            "equity_multiplier": em_val,
            "roe_dupont": roe_dupont,
            "interpretation": interpretation,
        }

    @staticmethod
    def _key_ratios(ratios: dict[str, Any]) -> dict[str, Any]:
        """
        提取八大关键财务指标，每个指标附带解释说明。

        八大指标：
        1. 资产负债率 = 总负债 / 总资产 × 100%
        2. 净利率 = 净利润 / 营业收入 × 100%
        3. 毛利率 = 毛利润 / 营业收入 × 100%
        4. 营收增长率 = (当年营收 / 上年营收 - 1) × 100%
        5. 净利润增长率 = (当年净利润 / 上年净利润 - 1) × 100%
        6. 资产周转率 = 营业收入 / 总资产
        7. 权益乘数 = 总资产 / 所有者权益
        8. ROE = 净利率 × 资产周转率 × 权益乘数（杜邦分析）
        """
        solv = ratios.get("solvency_ratios", {})
        prof = ratios.get("profitability_ratios", {})
        growth = ratios.get("growth_rates", {})
        oper = ratios.get("operational_ratios", {})
        dupont = ratios.get("dupont_analysis", {})

        def _explain(name: str, value: float | None, unit: str,
                     formula: str, benchmark: str, interpretation: str) -> dict[str, Any]:
            """构建单个指标的解释结构"""
            display = f"{value:.2f}{unit}" if value is not None else "N/A"
            return {
                "name": name,
                "value": value,
                "display": display,
                "unit": unit,
                "formula": formula,
                "benchmark": benchmark,
                "interpretation": interpretation,
            }

        items: list[dict[str, Any]] = []

        # 1. 资产负债率
        dar = solv.get("debt_to_asset_ratio", {}).get("value")
        items.append(_explain(
            "资产负债率", dar, "%",
            "总负债 ÷ 总资产 × 100%",
            "通常 <60% 为安全，>80% 为高风险",
            _interpret_dar(dar),
        ))

        # 2. 净利率
        nm = prof.get("net_margin", {}).get("value")
        items.append(_explain(
            "净利率", nm, "%",
            "净利润 ÷ 营业收入 × 100%",
            "通常 >5% 为良好，>10% 为优秀",
            _interpret_generic(nm, "净利率", 5, 10, "越高说明盈利能力越强"),
        ))

        # 3. 毛利率
        gm = prof.get("gross_margin", {}).get("value")
        items.append(_explain(
            "毛利率", gm, "%",
            "毛利润 ÷ 营业收入 × 100%",
            "不同行业差异大，越高越好",
            _interpret_generic(gm, "毛利率", 20, 40, "反映产品或服务的核心竞争力"),
        ))

        # 4. 营收增长率
        rg = growth.get("revenue_growth", {}).get("value")
        items.append(_explain(
            "营收增长率", rg, "%",
            "（当年营收 ÷ 上年营收 - 1）× 100%",
            "通常 >10% 为高速增长",
            _interpret_growth(rg, "营收"),
        ))

        # 5. 净利润增长率
        npg = growth.get("net_profit_growth", {}).get("value")
        items.append(_explain(
            "净利润增长率", npg, "%",
            "（当年净利润 ÷ 上年净利润 - 1）× 100%",
            "通常 >10% 为良好",
            _interpret_growth(npg, "净利润"),
        ))

        # 6. 资产周转率
        at = oper.get("asset_turnover", {}).get("value")
        items.append(_explain(
            "资产周转率", at, "次",
            "营业收入 ÷ 总资产",
            "通常 >0.5 为正常，>1.0 为高效",
            _interpret_at(at),
        ))

        # 7. 权益乘数
        em = solv.get("equity_multiplier", {}).get("value")
        items.append(_explain(
            "权益乘数", em, "",
            "总资产 ÷ 所有者权益",
            "通常 1.5-2.5 为正常范围",
            _interpret_em(em),
        ))

        # 8. ROE（杜邦分析）
        roe_dupont = dupont.get("roe_dupont")
        items.append(_explain(
            "ROE（净资产收益率）", roe_dupont, "%",
            "净利率 × 资产周转率 × 权益乘数",
            "通常 >10% 为优秀，>15% 为卓越",
            _interpret_roe(roe_dupont),
        ))

        return {"items": items, "total": len(items),
                "available": sum(1 for it in items if it["value"] is not None)}

    @staticmethod
    def _health_score(
        ratios: dict[str, Any], get_val
    ) -> dict[str, Any]:
        """综合财务健康评分（0-100），数值越高越健康"""
        score = 50.0
        details = []

        # 流动比率评估
        cr = ratios.get("liquidity_ratios", {}).get("current_ratio", {}).get("value")
        if cr is not None:
            if cr >= 2:
                score += 10
                details.append("流动比率优秀（≥2） (+10)")
            elif cr >= 1.5:
                score += 5
                details.append("流动比率良好（≥1.5） (+5)")
            elif cr >= 1:
                score += 0
                details.append("流动比率一般（≥1） (+0)")
            else:
                score -= 10
                details.append("流动比率偏低（<1），存在短期偿债风险 (-10)")
        else:
            details.append("流动比率：数据不足，跳过评估")

        # 资产负债率评估
        dar = ratios.get("solvency_ratios", {}).get("debt_to_asset_ratio", {}).get("value")
        if dar is not None:
            if dar < 40:
                score += 10
                details.append("资产负债率低（<40%），偿债能力强 (+10)")
            elif dar < 60:
                score += 5
                details.append("资产负债率适中（40%-60%） (+5)")
            elif dar < 80:
                score -= 5
                details.append("资产负债率偏高（60%-80%） (-5)")
            else:
                score -= 10
                details.append("资产负债率过高（≥80%），存在较大偿债风险 (-10)")
        else:
            details.append("资产负债率：数据不足，跳过评估")

        # ROE 评估
        roe = ratios.get("profitability_ratios", {}).get("roe", {}).get("value")
        if roe is not None:
            if roe >= 15:
                score += 10
                details.append("ROE 卓越（≥15%） (+10)")
            elif roe >= 10:
                score += 5
                details.append("ROE 良好（≥10%） (+5)")
            elif roe >= 5:
                score += 0
                details.append("ROE 一般（≥5%） (+0)")
            else:
                score -= 10
                details.append("ROE 偏低（<5%） (-10)")
        else:
            details.append("ROE：数据不足，跳过评估")

        # 营收增长率评估
        rg = ratios.get("growth_rates", {}).get("revenue_growth", {}).get("value")
        if rg is not None:
            if rg >= 20:
                score += 10
                details.append("营收高增长（≥20%） (+10)")
            elif rg >= 10:
                score += 5
                details.append("营收稳健增长（≥10%） (+5)")
            elif rg >= 0:
                score += 0
                details.append("营收持平（≥0%） (+0)")
            else:
                score -= 10
                details.append("营收下滑（<0%） (-10)")
        else:
            details.append("营收增长率：数据不足，跳过评估")

        # 净利润增长率评估
        npg = ratios.get("growth_rates", {}).get("net_profit_growth", {}).get("value")
        if npg is not None:
            if npg >= 20:
                score += 10
                details.append("净利润高增长（≥20%） (+10)")
            elif npg >= 10:
                score += 5
                details.append("净利润稳健增长（≥10%） (+5)")
            elif npg >= 0:
                score += 0
                details.append("净利润持平（≥0%） (+0)")
            else:
                score -= 10
                details.append("净利润下滑（<0%） (-10)")
        else:
            details.append("净利润增长率：数据不足，跳过评估")

        # 限制在 0-100 之间
        score = max(0, min(100, score))

        # 等级
        if score >= 80:
            grade = "优秀"
        elif score >= 60:
            grade = "良好"
        elif score >= 40:
            grade = "一般"
        elif score >= 20:
            grade = "较差"
        else:
            grade = "危险"

        return {
            "score": score,
            "grade": grade,
            "details": details,
        }


def _interpret_dar(dar: float | None) -> str:
    """解释资产负债率"""
    if dar is None:
        return "数据不足，无法评估公司负债水平。"
    if dar > 80:
        return f"资产负债率 {dar:.1f}%，处于高位，公司负债压力较大，存在较高偿债风险。"
    elif dar > 60:
        return f"资产负债率 {dar:.1f}%，处于中等偏高水平，需关注负债结构和偿债能力。"
    elif dar > 40:
        return f"资产负债率 {dar:.1f}%，处于合理区间，财务杠杆运用适度。"
    else:
        return f"资产负债率 {dar:.1f}%，处于低位，财务结构保守，偿债能力强但杠杆利用不足。"


def _interpret_generic(value: float | None, name: str,
                       good: float, excellent: float, note: str) -> str:
    """通用指标解释"""
    if value is None:
        return f"{name}数据不足，无法评估。"
    if value >= excellent:
        return f"{name} {value:.1f}%，表现优秀。" + note
    elif value >= good:
        return f"{name} {value:.1f}%，处于良好水平。"
    elif value >= 0:
        return f"{name} {value:.1f}%，水平偏低，建议关注改善空间。"
    else:
        return f"{name} {value:.1f}%，为负值，存在经营压力。"


def _interpret_growth(growth: float | None, item_name: str) -> str:
    """解释增长率"""
    if growth is None:
        return f"{item_name}增长率数据不足，无法评估增长趋势。"
    if growth >= 20:
        return f"{item_name}同比增长 {growth:.1f}%，高速增长，经营势头强劲，但需关注增长的可持续性。"
    elif growth >= 10:
        return f"{item_name}同比增长 {growth:.1f}%，稳健增长，经营状况良好。"
    elif growth >= 0:
        return f"{item_name}同比增长 {growth:.1f}%，增速放缓，需关注市场变化和竞争态势。"
    elif growth >= -10:
        return f"{item_name}同比下降 {abs(growth):.1f}%，出现小幅下滑，建议分析下滑原因并及时应对。"
    else:
        return f"{item_name}同比下降 {abs(growth):.1f}%，大幅下滑，存在经营风险，需高度警惕。"


def _interpret_at(at: float | None) -> str:
    """解释资产周转率"""
    if at is None:
        return "资产周转率数据不足，无法评估资产使用效率。"
    if at >= 1.0:
        return f"资产周转率 {at:.2f}次，资产使用效率高，营运能力强。"
    elif at >= 0.5:
        return f"资产周转率 {at:.2f}次，资产使用效率正常。"
    elif at >= 0.3:
        return f"资产周转率 {at:.2f}次，效率偏低，建议关注资产利用率和产能优化。"
    else:
        return f"资产周转率 {at:.2f}次，效率过低，可能存在资产闲置或产能过剩问题。"


def _interpret_em(em: float | None) -> str:
    """解释权益乘数"""
    if em is None:
        return "权益乘数数据不足，无法评估财务杠杆水平。"
    if em > 4:
        return f"权益乘数 {em:.2f}，财务杠杆较高，负债占比大，偿债压力值得关注。"
    elif em > 2.5:
        return f"权益乘数 {em:.2f}，财务杠杆偏高，需关注债务风险。"
    elif em >= 1.5:
        return f"权益乘数 {em:.2f}，处于正常范围，财务杠杆运用合理。"
    elif em >= 1.0:
        return f"权益乘数 {em:.2f}，财务杠杆较低，经营偏保守。"
    else:
        return f"权益乘数 {em:.2f}，所有者权益为负或极低，财务状况需要重点关注。"


def _interpret_roe(roe: float | None) -> str:
    """解释 ROE"""
    if roe is None:
        return "ROE 数据不足，无法通过杜邦分析评估股东回报水平。"
    if roe >= 20:
        return f"ROE {roe:.1f}%，卓越水平，为股东创造了丰厚回报。"
    elif roe >= 15:
        return f"ROE {roe:.1f}%，优秀水平，股东回报率较高。"
    elif roe >= 10:
        return f"ROE {roe:.1f}%，良好水平，股东回报合理。"
    elif roe >= 5:
        return f"ROE {roe:.1f}%，一般水平，股东回报偏低，建议关注盈利能力提升。"
    elif roe >= 0:
        return f"ROE {roe:.1f}%，偏低，盈利能力不足。"
    else:
        return f"ROE {roe:.1f}%，为负值，公司处于亏损状态，股东权益在缩水。"


def _growth_risk_assessment(growth: float | None, item_name: str) -> str:
    """评估增长率风险"""
    if growth is None:
        return "数据不足"
    if growth >= 20:
        return f"{item_name}高速增长，需关注增长的可持续性"
    elif growth >= 10:
        return f"{item_name}稳健增长，经营状况良好"
    elif growth >= 0:
        return f"{item_name}增速放缓，需关注市场变化"
    elif growth >= -10:
        return f"{item_name}出现小幅下滑，建议分析下滑原因"
    else:
        return f"{item_name}大幅下滑，存在经营风险，需警惕"


def _turnover_risk(turnover: float | None) -> str:
    """评估资产周转率风险"""
    if turnover is None:
        return "数据不足"
    if turnover >= 1:
        return "资产周转效率高"
    elif turnover >= 0.5:
        return "资产周转效率正常"
    elif turnover >= 0.3:
        return "资产周转效率偏低，关注资产利用率"
    else:
        return "资产周转效率过低，可能存在资产闲置或产能过剩"
