"""
确定性规则抽取器
当 LLM 返回的财务数据字段为空时，用正则表达式从输入文本中兜底提取。
所有金额统一为"亿元"的数字（如 12.80 表示 12.80 亿元）。
"""

import re
import logging
from typing import Any

logger = logging.getLogger(__name__)


def _find_first(text: str, patterns: list[str]) -> float | None:
    """按顺序尝试多个正则模式，返回第一个匹配的浮点数"""
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                raw = match.group(1).replace(",", "").replace("，", "").replace(" ", "")
                return float(raw)
            except (ValueError, TypeError, AttributeError):
                continue
    return None


def extract_financial_data(text: str) -> dict[str, float | None]:
    """
    从年报文本中规则抽取财务数据。

    所有返回值均为"亿元"单位的纯数字，如 12.80 表示 12.80 亿元。
    如果无法确定，返回 None。
    """
    result: dict[str, float | None] = {
        "revenue_current": None,
        "revenue_previous": None,
        "net_profit_current": None,
        "net_profit_previous": None,
        "total_assets": None,
        "total_liabilities": None,
        "total_equity": None,
        "gross_profit": None,
        "operating_cash_flow": None,
    }

    # ================================================================
    # 1. 营业收入（当年）
    # ================================================================
    result["revenue_current"] = _find_first(text, [
        # "2024年度公司实现营业收入12.80亿元"
        r"20\d{2}年度[公司本集团]{0,4}实现营[业收]{1,2}(?:总)?收入[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "公司实现营业收入12.80亿元"
        r"公司实现营[业收]{1,2}(?:总)?收入[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "实现营业收入 12.80 亿元"
        r"实现营[业收]{1,2}(?:总)?收入[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "营业收入12.80亿元"（取第一个匹配）
        r"营[业收]{1,2}(?:总)?收入[约达为]{0,2}\s*([\d,.]+)\s*亿",
    ])

    # ================================================================
    # 2. 营业收入（上年）
    # ================================================================
    result["revenue_previous"] = _find_first(text, [
        # "2023年度公司实现营业收入10.20亿元"
        r"20\d{2}年度[公司本集团]{0,4}实现营[业收]{1,2}(?:总)?收入[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "上年营业收入10.20亿元"
        r"上年[度]*\s*营[业收]{1,2}(?:总)?收入[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "较2023年度的10.20亿元" — 在营收上下文中
        r"较20\d{2}年[度]*的\s*([\d,.]+)\s*亿",
        # "同比增长" 前面的年份数据：找第二个营业收入...亿
    ])

    # 如果 revenue_previous 和 revenue_current 相同（都匹配到同一个），尝试从"上年"模式重新提取
    if (result["revenue_previous"] is not None
            and result["revenue_current"] is not None
            and abs(result["revenue_previous"] - result["revenue_current"]) < 0.001):
        # 尝试从 "上年...亿元" 或第二处 "营业收入...亿元" 提取
        for m in re.finditer(r"营[业收]{1,2}(?:总)?收入[约达为]{0,2}\s*([\d,.]+)\s*亿", text):
            val = float(m.group(1).replace(",", "").replace("，", "").replace(" ", ""))
            if abs(val - result["revenue_current"]) > 0.001:
                result["revenue_previous"] = val
                break

    # ================================================================
    # 3. 净利润（当年）
    # ================================================================
    result["net_profit_current"] = _find_first(text, [
        # "归属于母公司股东的净利润1.35亿元"
        r"归属于[母本]公司(?:所有者|股东)?的?\s*净利润[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "实现归属于母公司股东的净利润1.35亿元"
        r"实现归属于[母本]公司(?:所有者|股东)?的?\s*净利润[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "实现净利润1.35亿元"
        r"实现净利润[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "净利润1.35亿元"（取第一个）
        r"(?<![归属于母公司])净利润[约达为]{0,2}\s*([\d,.]+)\s*亿",
    ])

    # ================================================================
    # 4. 净利润（上年）
    # ================================================================
    result["net_profit_previous"] = _find_first(text, [
        # "2023年度公司实现归属于母公司股东的净利润0.95亿元"
        r"20\d{2}年度[公司本集团]{0,4}实现归属于[母本]公司(?:所有者|股东)?的?\s*净利润[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "上年净利润0.95亿元"
        r"上年[度]*\s*(?:归属于[母本]公司(?:所有者|股东)?的?\s*)?净利润[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "较2023年度的0.95亿元" (in net profit context - broader match)
    ])

    # 重复值去重：（同上逻辑）
    if (result["net_profit_previous"] is not None
            and result["net_profit_current"] is not None
            and abs(result["net_profit_previous"] - result["net_profit_current"]) < 0.001):
        for m in re.finditer(r"(?:归属于[母本]公司(?:所有者|股东)?的?\s*)?净利润[约达为]{0,2}\s*([\d,.]+)\s*亿", text):
            val = float(m.group(1).replace(",", "").replace("，", "").replace(" ", ""))
            if abs(val - result["net_profit_current"]) > 0.001:
                result["net_profit_previous"] = val
                break

    # ================================================================
    # 5. 总资产
    # ================================================================
    result["total_assets"] = _find_first(text, [
        # "2024年末公司总资产为28.60亿元"
        r"总资产为?\s*([\d,.]+)\s*亿",
        # "总资产28.60亿元"
        r"总资产[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # "期末总资产28.60亿元"
        r"期末总资产[约达为]{0,2}\s*([\d,.]+)\s*亿",
    ])

    # ================================================================
    # 6. 总负债
    # ================================================================
    result["total_liabilities"] = _find_first(text, [
        r"总负债为?\s*([\d,.]+)\s*亿",
        r"总负债[约达为]{0,2}\s*([\d,.]+)\s*亿",
        r"期末总负债[约达为]{0,2}\s*([\d,.]+)\s*亿",
    ])

    # ================================================================
    # 7. 所有者权益（股东权益）
    # ================================================================
    result["total_equity"] = _find_first(text, [
        # "所有者权益为17.40亿元"
        r"(?:所有者|股东)(?:权益)[为约达]{0,2}\s*([\d,.]+)\s*亿",
        # "所有者权益17.40亿元"
        r"(?:所有者|股东)(?:权益)\s*([\d,.]+)\s*亿",
        # "期末股东权益17.40亿元"
        r"期末(?:所有者|股东)(?:权益)[约达为]{0,2}\s*([\d,.]+)\s*亿",
    ])

    # ================================================================
    # 8. 毛利润
    # ================================================================
    result["gross_profit"] = _find_first(text, [
        r"毛利润为?\s*([\d,.]+)\s*亿",
        r"毛利润[约达为]{0,2}\s*([\d,.]+)\s*亿",
        r"实现毛利润[约达为]{0,2}\s*([\d,.]+)\s*亿",
        # 如果文本有毛利率但没有毛利润数字，从营业收入×毛利率推算
    ])

    # ================================================================
    # 9. 经营活动产生的现金流量净额
    # ================================================================
    result["operating_cash_flow"] = _find_first(text, [
        r"经营活动[产生产生的]{0,4}现金流量\s*净额[约达为]{0,2}\s*([\d,.]+)\s*亿",
        r"经营[活动]*现金流[量]*(?:净额)?[约达为]{0,2}\s*([\d,.]+)\s*亿",
        r"经营活动[产生产生的]{0,4}现金流量净额\s*为?\s*([\d,.]+)\s*亿",
    ])

    # 统计有效字段数
    filled = {k: v for k, v in result.items() if v is not None}
    if filled:
        logger.info("规则兜底抽取到 %d/%d 项财务数据: %s",
                     len(filled), len(result), list(filled.keys()))
    else:
        logger.warning("规则兜底未抽取到任何财务数据")

    return result


def extract_company_info(text: str) -> dict[str, Any]:
    """从文本中规则抽取公司基本信息（增强版，支持 PDF 标题等多种模式）"""
    info: dict[str, Any] = {
        "company_name": None,
        "report_year": None,
        "main_business": None,
        "industry": None,
    }

    # ================================================================
    # 1. 公司名称提取（多策略，按优先级排序）
    # ================================================================
    candidates: list[tuple[str, int]] = []  # (name, priority, higher=better)

    # --- 策略 A: 标题模式（最高优先级） ---
    # 匹配 "某某科技股份有限公司2024年年度报告" / "某某科技股份有限公司 2024 年年度报告"
    title_patterns = [
        # 公司名 + 年份 + 年年度报告
        r'(.+?(?:股份有限公司|有限责任公司|有限公司|集团有限公司))\s*20\d{2}\s*年\s*年\s*度\s*报\s*告',
        # 公司名 + 空格 + 年份 + 年度报告
        r'(.+?(?:股份有限公司|有限责任公司|有限公司|集团有限公司))\s*20\d{2}\s*年\s*度\s*报\s*告',
        # 公司名 + 年份年度报告（无空格）
        r'(.+?(?:股份有限公司|有限责任公司|有限公司|集团有限公司))\s*20\d{2}\s*年\s*度\s*报\s*告\s*显\s*示',
    ]
    for pat in title_patterns:
        m = re.search(pat, text)
        if m:
            name = m.group(1).strip()
            # 去掉开头的标点符号和空白
            name = re.sub(r'^[\s,，。.、：:·「」【】《》""''*#—–-]+', '', name)
            if len(name) >= 4 and not re.search(
                r'^(?:第一节|释义|报告期|重要提示|目录|声明|备查文件|释义及)',
                name,
            ):
                candidates.append((name, 100))
                logger.info("公司名-标题模式命中: %s", name)
                break

    # --- 策略 B: 字段模式 ---
    field_label_patterns = [
        r'公司名称[：:]\s*(.+?)(?:\n|。|，|;|；|$)',
        r'公司全称[：:]\s*(.+?)(?:\n|。|，|;|；|$)',
        r'中文名称[：:]\s*(.+?)(?:\n|。|，|;|；|$)',
        r'发行人名称[：:]\s*(.+?)(?:\n|。|，|;|；|$)',
        r'上市公司名称[：:]\s*(.+?)(?:\n|。|，|;|；|$)',
    ]
    for pat in field_label_patterns:
        m = re.search(pat, text)
        if m:
            name = m.group(1).strip()
            name = re.sub(r'^[\s,，。.、：:·]+', '', name)
            if len(name) >= 4:
                candidates.append((name, 90))
                logger.info("公司名-字段模式命中: %s", name)
                break

    # --- 策略 C: 通用公司后缀扫描（前 1500 字符） ---
    # 在 PDF 第一页标题区域扫描带有公司后缀的名称
    prefix_text = text[:1500]
    company_suffixes = [
        '股份有限公司', '有限责任公司', '集团有限公司', '有限公司',
    ]
    found_names: list[tuple[str, int, int]] = []  # (name, pos, suffix_len)
    for suffix in company_suffixes:
        idx = 0
        while True:
            idx = prefix_text.find(suffix, idx)
            if idx == -1:
                break
            # 向前提取公司名起始位置（最多 40 个字符）
            start = max(0, idx - 40)
            before = prefix_text[start:idx]
            # 找到公司名的真正起始（跳过前导标点/空白/换行）
            name_start_in_before = 0
            for sep_char in ['\n', '\r', '。', '，', '；', '、', '：', ':', ' ']:
                pos = before.rfind(sep_char)
                if pos >= 0:
                    # 检查分隔符后面是否全是标点/空白
                    after_sep = before[pos+1:].strip()
                    if after_sep:
                        name_start_in_before = max(name_start_in_before, pos + 1)
            company_name = before[name_start_in_before:] + suffix
            company_name = company_name.strip()
            company_name = re.sub(r'^[\s,，。.、：:·「」【】《》""''*#—–-]+', '', company_name)

            # 过滤无效候选
            invalid_prefixes = [
                '第一节', '释义', '报告期', '重要提示', '目录', '声明',
                '备查文件', '释义及', '重大风险', '公司代码', '股票简称',
                '第一节重要', '报告期内', '公司信息', '联系人和',
            ]
            is_valid = (
                len(company_name) >= 6
                and not any(company_name.startswith(p) for p in invalid_prefixes)
                and not re.match(r'^[\d\s,，。.、：:·—–-]+$', company_name)
            )
            if is_valid:
                found_names.append((company_name, idx, len(suffix)))

            idx += len(suffix)

    # 在扫描结果中选最优：优先选位置靠前且后缀更完整的
    if found_names:
        # 按 (位置, -后缀长度) 排序：位置越靠前越好，后缀越长越好
        found_names.sort(key=lambda x: (x[1], -x[2]))
        best = found_names[0][0]
        candidates.append((best, 80))
        logger.info("公司名-后缀扫描命中: %s", best)

    # --- 策略 D: 从文本开头提取（最后兜底） ---
    # 如果前述策略都没匹配到，尝试从文本第一行提取
    if not candidates:
        first_line = text.strip().split('\n')[0].strip()
        first_line = re.sub(r'^[\s,，。.、：:·「」【】《》""''*#0-9—–-]+', '', first_line)
        if len(first_line) >= 4 and len(first_line) <= 60:
            candidates.append((first_line, 50))
            logger.info("公司名-首行兜底命中: %s", first_line)

    # --- 选择最佳候选 ---
    if candidates:
        candidates.sort(key=lambda x: x[1], reverse=True)
        info["company_name"] = candidates[0][0]

    # ================================================================
    # 2. 年报年份提取
    # ================================================================
    year_patterns = [
        # "2024年年度报告" / "2024 年年度报告"
        r'(20\d{2})\s*年\s*年\s*度\s*报\s*告',
        # "2024年度报告" / "2024 年度报告"
        r'(20\d{2})\s*年\s*度\s*报\s*告',
        # "报告年份：2024" / "报告年份: 2024"
        r'报告年份[：:]\s*(20\d{2})',
        # "2024年年度报告显示"
        r'(20\d{2})\s*年\s*年\s*度\s*报\s*告\s*显\s*示',
        # "2024年度" (较宽泛)
        r'(20\d{2})\s*年\s*度',
        # "2024 年" (最宽泛，放在后面)
        r'(20\d{2})\s*年',
    ]
    for pat in year_patterns:
        m = re.search(pat, text)
        if m:
            info["report_year"] = m.group(1)
            logger.info("年报年份命中: %s", info["report_year"])
            break

    # ================================================================
    # 3. 主营业务提取
    # ================================================================
    main_biz_patterns = [
        # "公司主营业务为智能制造设备、工业软件和数据服务"
        r'公司主营业务为\s*(.+?)(?:。|；|\n\n|\n(?=[A-Z一-鿿]{10,}))',
        # "主营业务为智能制造设备、工业软件和数据服务"
        r'主营业务为\s*(.+?)(?:。|；|\n\n|\n(?=[A-Z一-鿿]{10,}))',
        # "主营业务：智能制造设备、工业软件和数据服务"
        r'主营业务[：:]\s*(.+?)(?:\n|。|；)',
        # "公司主营业务：..."
        r'公司主营业务[：:]\s*(.+?)(?:\n|。|；)',
        # "公司主营业务是..."
        r'公司主营业务是\s*(.+?)(?:。|；|\n)',
        # "经营范围：..."
        r'经营范围[：:]\s*(.+?)(?:\n|。|；)',
        # "公司经营范围为..."
        r'公司经营范围为\s*(.+?)(?:。|；|\n)',
    ]
    for pat in main_biz_patterns:
        m = re.search(pat, text)
        if m:
            biz = m.group(1).strip()
            biz = re.sub(r'\s+', ' ', biz)  # 压缩空白
            if len(biz) >= 2:
                info["main_business"] = biz[:200]
                logger.info("主营业务命中: %s", info["main_business"][:80])
                break

    # ================================================================
    # 4. 行业提取
    # ================================================================
    industry_patterns = [
        # "公司所属行业为智能制造与工业软件行业"
        r'公司所属行业为\s*(.+?)(?:。|，|；|\n|$)',
        # "所属行业：智能制造与工业软件行业"
        r'所属行业[：:]\s*(.+?)(?:\n|。|，|；|$)',
        # "所属行业为..."
        r'所属行业为\s*(.+?)(?:\n|。|，|；|$)',
        # "公司属于 XX 行业"
        r'公司属于\s*(.+?行业)(?:。|，|；|\n|$)',
        # "行业：..."
        r'行业[：:]\s*(.+?)(?:\n|。|，|；|$)',
        # "所属行业类别：..."
        r'(?:所属)?行业类别[：:]\s*(.+?)(?:\n|。|，|；|$)',
        # Generic "属于 XX 行业"
        r'属于\s*(.+?行业)(?:。|，|；|\n|$)',
    ]
    for pat in industry_patterns:
        m = re.search(pat, text)
        if m:
            ind = m.group(1).strip()
            ind = re.sub(r'\s+', '', ind)
            if len(ind) >= 2:
                info["industry"] = ind[:100]
                logger.info("行业命中: %s", info["industry"])
                break

    # 汇总日志
    filled = {k: v for k, v in info.items() if v is not None}
    if filled:
        logger.info("规则兜底-公司信息抽取到 %d/%d 项: %s",
                     len(filled), len(info), list(filled.keys()))
    else:
        logger.warning("规则兜底-公司信息未抽取到任何字段")

    return info
