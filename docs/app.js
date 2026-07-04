/**
 * AI4S 年报分析智能体 - GitHub Pages 静态展示版
 * 使用内置模拟数据展示完整分析流程，无需后端 API
 */

// ============================================================
// GitHub Pages 静态模式标识
// ============================================================
const GITHUB_PAGES_MODE = true;

// ============================================================
// 全局状态
// ============================================================
const state = {
    mode: 'text',       // 'text' | 'file'
    selectedFile: null,
    isAnalyzing: false,
    charts: {},         // 存储 Chart.js 实例
};

// ============================================================
// DOM 元素引用
// ============================================================
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const els = {
    textInput: $('#textInput'),
    fileInput: $('#fileInput'),
    uploadArea: $('#uploadArea'),
    fileInfo: $('#fileInfo'),
    fileName: $('#fileName'),
    fileSize: $('#fileSize'),
    btnRemoveFile: $('#btnRemoveFile'),
    btnAnalyze: $('#btnAnalyze'),
    btnClear: $('#btnClear'),
    btnLoadSample: $('#btnLoadSample'),
    workflowSection: $('#workflowSection'),
    workflowSteps: $('#workflowSteps'),
    progressFill: $('#progressFill'),
    progressText: $('#progressText'),
    resultsContainer: $('#resultsContainer'),
    errorMessage: $('#errorMessage'),
    infoMessage: $('#infoMessage'),
    companyInfoGrid: $('#companyInfoGrid'),
    dupontBox: $('#dupontBox'),
    mgmtSection: $('#mgmtSection'),
    mgmtContent: $('#mgmtContent'),
    riskSection: $('#riskSection'),
    riskScoreBadge: $('#riskScoreBadge'),
    riskCards: $('#riskCards'),
    reportSection: $('#reportSection'),
    reportContent: $('#reportContent'),
};

/** 安全获取 tbody 元素 */
function getTbody(id) {
    const table = document.getElementById(id);
    return table ? table.querySelector('tbody') : null;
}

// ============================================================
// 初始化
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initUpload();
    initButtons();
});

// ============================================================
// Tab 切换
// ============================================================
function initTabs() {
    const tabBtns = $$('.tab-btn');
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            state.mode = btn.dataset.tab;
            $$('.tab-panel').forEach(p => p.classList.remove('active'));
            if (state.mode === 'text') {
                $('#textPanel').classList.add('active');
            } else {
                $('#filePanel').classList.add('active');
            }
        });
    });
}

// ============================================================
// 文件上传
// ============================================================
function initUpload() {
    const area = els.uploadArea;
    const input = els.fileInput;

    area.addEventListener('click', () => input.click());

    area.addEventListener('dragover', (e) => {
        e.preventDefault();
        area.classList.add('drag-over');
    });

    area.addEventListener('dragleave', () => {
        area.classList.remove('drag-over');
    });

    area.addEventListener('drop', (e) => {
        e.preventDefault();
        area.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file) handleFile(file);
    });

    input.addEventListener('change', () => {
        const file = input.files[0];
        if (file) handleFile(file);
    });

    els.btnRemoveFile.addEventListener('click', () => {
        state.selectedFile = null;
        input.value = '';
        els.fileInfo.style.display = 'none';
        els.uploadArea.style.display = '';
    });
}

function handleFile(file) {
    const validExts = ['.pdf', '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'];
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    if (!validExts.includes(ext)) {
        showError('不支持的文件格式，请上传 PDF 或图片文件');
        return;
    }
    if (file.size > 20 * 1024 * 1024) {
        showError('文件大小超过 20MB 限制');
        return;
    }
    state.selectedFile = file;
    els.fileName.textContent = file.name;
    els.fileSize.textContent = formatFileSize(file.size);
    els.fileInfo.style.display = 'flex';
    els.uploadArea.style.display = 'none';
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / 1024 / 1024).toFixed(1) + ' MB';
}

// ============================================================
// 按钮事件
// ============================================================
function initButtons() {
    els.btnAnalyze.addEventListener('click', startAnalysis);
    els.btnClear.addEventListener('click', clearAll);
    els.btnLoadSample.addEventListener('click', loadSample);
}

// ============================================================
// 开始分析（GitHub Pages 静态版）
// ============================================================
async function startAnalysis() {
    if (state.isAnalyzing) return;

    if (state.mode === 'file') {
        // 文件上传模式：显示提示信息
        showInfo('GitHub Pages 静态版不运行后端，PDF/图片真实识别请参考演示视频或本地运行完整版。请切换到"粘贴文本"标签页体验模拟分析。');
        return;
    }

    // 文本模式
    const text = els.textInput.value.trim();
    if (text.length < 100) {
        showError(`请输入至少 100 字的年报文本（当前 ${text.length} 字）`);
        return;
    }

    state.isAnalyzing = true;
    els.btnAnalyze.disabled = true;
    els.btnAnalyze.innerHTML = '<span class="spinner"></span> 分析中...';
    hideMessages();
    resetResults();
    showWorkflow();

    try {
        // 模拟工作流动画，逐步完成各步骤
        await simulateWorkflow();
        // 展示内置模拟分析结果
        const result = getMockResult();
        renderResults(result);
    } catch (e) {
        showError('展示模拟数据时出错: ' + (e.message || '未知错误'));
        els.workflowSection.style.display = 'none';
    } finally {
        state.isAnalyzing = false;
        els.btnAnalyze.disabled = false;
        els.btnAnalyze.innerHTML = '<span class="btn-icon">🔍</span> 开始分析';
    }
}

// ============================================================
// 模拟工作流动画
// ============================================================
function showWorkflow() {
    els.workflowSection.style.display = '';
    els.workflowSteps.innerHTML = '';
    els.progressFill.style.width = '0%';
    els.progressText.textContent = '准备启动 Agent 工作流（模拟）...';

    const stepNames = [
        '接收年报输入',
        '解析文本、PDF 或图片内容',
        '调用 qwen-plus / qwen3-vl-plus 完成信息理解',
        '结构化抽取公司信息和财务字段',
        '调用 Python 工具计算财务指标',
        '读取 finance_kb.md 财务知识库',
        '生成风险分析和综合报告',
        '前端展示图表、指标和报告',
    ];

    stepNames.forEach((name, i) => {
        const step = document.createElement('div');
        step.className = 'workflow-step';
        step.id = `step-${i}`;
        step.innerHTML = `
            <div class="step-indicator pending">${i + 1}</div>
            <div class="step-content">
                <div class="step-name">${name}</div>
                <div class="step-message">等待中...</div>
            </div>
        `;
        els.workflowSteps.appendChild(step);
    });
}

async function simulateWorkflow() {
    const totalSteps = 8;
    const stepData = [
        { step: 0, message: '收到文本输入，共 1,200 字符', duration: 0.3 },
        { step: 1, message: '文本解析完成，识别为年报正文内容', duration: 0.5 },
        { step: 2, message: 'qwen-plus 完成信息理解，提取关键语义', duration: 0.8, is_llm: true },
        { step: 3, message: '结构化抽取完成：公司信息 8 项，财务字段 9 项', duration: 0.6, is_llm: true },
        { step: 4, message: 'Python 工具计算完成：8 大财务指标 <span class="step-badge python">Python本地计算</span>', duration: 0.5, is_python: true },
        { step: 5, message: 'finance_kb.md 知识库已加载，注入分析基准', duration: 0.4 },
        { step: 6, message: '综合报告生成完成，包含 5 大分析章节', duration: 0.7, is_llm: true },
        { step: 7, message: '图表渲染完成，结果已就绪', duration: 0.3 },
    ];

    for (let i = 0; i < stepData.length; i++) {
        const s = stepData[i];
        // 更新当前步骤为运行中
        updateStepUI(s.step, 'running', s.step + 1, s.step === 4 ? '●' : undefined);
        els.progressFill.style.width = ((i) / totalSteps * 100) + '%';
        els.progressText.textContent = `正在执行第 ${i + 1}/${totalSteps} 步...`;

        // 模拟处理延迟
        await sleep(s.duration * 1000 + 200);

        // 更新步骤为完成
        updateStepUI(s.step, 'completed', '✓', undefined, s.message, s.is_python, s.is_llm, s.duration);

        // 更新进度条
        const completed = i + 1;
        els.progressFill.style.width = (completed / totalSteps * 100) + '%';
        els.progressText.textContent = `已完成 ${completed}/${totalSteps} 步`;
    }

    els.progressText.textContent = '✅ 分析完成！（静态展示版模拟数据）';
}

function updateStepUI(stepIndex, status, indicatorContent, _, message, isPython, isLlm, durationSec) {
    const stepEl = document.getElementById(`step-${stepIndex}`);
    if (!stepEl) return;

    const indicator = stepEl.querySelector('.step-indicator');
    const msgDiv = stepEl.querySelector('.step-message');

    indicator.className = 'step-indicator ' + status;
    indicator.textContent = indicatorContent;

    if (message) {
        let msgHtml = message;
        if (isPython) {
            msgHtml += ' <span class="step-badge python">Python本地计算</span>';
        }
        if (isLlm) {
            msgHtml += ' <span class="step-badge llm">LLM调用</span>';
        }
        if (durationSec) {
            msgHtml += ` <span class="step-duration">(${durationSec.toFixed(1)}s)</span>`;
        }
        msgDiv.innerHTML = msgHtml;
    }
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// ============================================================
// 内置模拟分析结果
// ============================================================
function getMockResult() {
    // 模拟数据基于示例年报文本（某某科技股份有限公司 2024 年报）
    return {
        company_info: {
            company_name: '某某科技股份有限公司',
            stock_code: '688XXX',
            stock_exchange: '上海证券交易所科创板',
            industry: '智能制造与工业软件',
            fiscal_year: '2024',
            main_business: '智能制造设备、工业软件和数据服务',
            registered_address: '上海市浦东新区张江高科技园区',
            legal_representative: '张某某',
            board_secretary: '李某某',
        },
        financial_data: {
            revenue_current: 12.80,       // 亿元
            revenue_previous: 10.20,
            net_profit_current: 1.35,
            net_profit_previous: 0.95,
            total_assets: 28.60,
            total_liabilities: 11.20,
            total_equity: 17.40,
            gross_profit: 4.10,
            operating_cash_flow: 1.05,
        },
        financial_ratios: {
            liquidity_ratios: {
                current_ratio: { value: 1.85, previous: 1.92, benchmark: '> 2.0' },
                quick_ratio: { value: 1.32, previous: 1.40, benchmark: '> 1.0' },
            },
            solvency_ratios: {
                debt_to_asset_ratio: { value: 39.16, previous: 42.53, benchmark: '< 60%' },
                debt_to_equity_ratio: { value: 64.37, previous: 74.03, benchmark: '< 100%' },
            },
            profitability_ratios: {
                gross_margin: { value: 32.03, previous: 30.85, benchmark: '行业差异大' },
                net_margin: { value: 10.55, previous: 9.31, benchmark: '> 5%' },
                operating_margin: { value: 14.22, previous: 12.65, benchmark: '越高越好' },
                roe: { value: 7.76, previous: 5.46, benchmark: '> 10% 优秀' },
                roa: { value: 4.72, previous: 3.32, benchmark: '> 5%' },
            },
            growth_rates: {
                revenue_growth: { value: 25.49, benchmark: '> 10%' },
                net_profit_growth: { value: 42.11, benchmark: '> 10%' },
                total_asset_growth: { value: 11.55, benchmark: '适度为佳' },
                equity_growth: { value: 8.52, benchmark: '越高越好' },
            },
            dupont_analysis: {
                net_margin: 10.55,
                asset_turnover: 0.45,
                equity_multiplier: 1.64,
                roe_dupont: 7.76,
                interpretation: 'ROE 主要由净利率驱动（10.55%），资产周转率偏低（0.45），权益乘数处于中低水平（1.64），反映公司采用稳健的财务策略，但对资产运营效率有提升空间。',
            },
            health_score: {
                score: 68,
                grade: '良好',
                details: [
                    '流动比率 1.85，接近健康水平',
                    '资产负债率 39.16%，处于安全区间',
                    '营收增长率 25.49%，增长动力强劲',
                    '净利润增长率 42.11%，盈利高速增长',
                    'ROE 7.76%，低于优秀水平（10%）',
                    '资产周转率较低，运营效率有待提升',
                ],
            },
            key_ratios: {
                items: [
                    {
                        name: '资产负债率',
                        value: 39.16,
                        display: '39.16%',
                        formula: '总负债(11.20亿) ÷ 总资产(28.60亿)',
                        benchmark: '< 60%',
                        interpretation: '处于健康区间，负债水平合理',
                    },
                    {
                        name: '净利率',
                        value: 10.55,
                        display: '10.55%',
                        formula: '净利润(1.35亿) ÷ 营业收入(12.80亿)',
                        benchmark: '> 5%',
                        interpretation: '盈利能力良好，高于基准线',
                    },
                    {
                        name: '毛利率',
                        value: 32.03,
                        display: '32.03%',
                        formula: '毛利润(4.10亿) ÷ 营业收入(12.80亿)',
                        benchmark: '行业差异大',
                        interpretation: '毛利率较高，体现技术附加值',
                    },
                    {
                        name: '营收增长率',
                        value: 25.49,
                        display: '25.49%',
                        formula: '本年营收 ÷ 上年营收 − 1',
                        benchmark: '> 10%',
                        interpretation: '营收高速增长，远超基准线',
                    },
                    {
                        name: '净利润增长率',
                        value: 42.11,
                        display: '42.11%',
                        formula: '本年净利润 ÷ 上年净利润 − 1',
                        benchmark: '> 10%',
                        interpretation: '利润增速显著高于营收增速，盈利能力提升',
                    },
                    {
                        name: '资产周转率',
                        value: 0.45,
                        display: '0.45 倍',
                        formula: '营业收入(12.80亿) ÷ 总资产(28.60亿)',
                        benchmark: '越高越好',
                        interpretation: '资产周转速度一般，有提升空间',
                    },
                    {
                        name: '权益乘数',
                        value: 1.64,
                        display: '1.64 倍',
                        formula: '总资产(28.60亿) ÷ 所有者权益(17.40亿)',
                        benchmark: '合理区间',
                        interpretation: '财务杠杆适度，财务风险可控',
                    },
                    {
                        name: 'ROE（杜邦分解）',
                        value: 7.76,
                        display: '7.76%',
                        formula: '净利率 × 资产周转率 × 权益乘数',
                        benchmark: '> 10% 优秀',
                        interpretation: 'ROE 处于中等水平，可通过提升周转率改善',
                    },
                ],
            },
        },
        management_changes: {
            changes: [
                {
                    position: '财务负责人',
                    previous_person: '王某某',
                    new_person: '陈某某',
                    reason: '原财务负责人因个人原因离任',
                    impact: '短期对财务系统运作有一定影响，但新任财务负责人拥有丰富的行业经验，预计过渡平稳',
                    change_date: '2024年9月',
                },
            ],
            summary: '报告期内发生 1 起管理层关键岗位变动（财务负责人），属于正常的个人原因离任。新任负责人已到位并完成交接，整体管理层保持稳定。',
        },
        risk_items: [
            {
                category: '市场竞争',
                description: '市场竞争加剧风险：智能制造与工业软件行业竞争日益激烈，公司面临来自国内外竞争对手的压力',
                severity: '中等',
                source_quote: '未来可能面临市场竞争加剧',
                mitigation: '持续加大研发投入，巩固技术护城河，拓展差异化市场',
            },
            {
                category: '客户集中度',
                description: '客户集中度较高风险：公司部分收入来源于少数大客户，客户集中度较高',
                severity: '中等',
                source_quote: '客户集中度较高',
                mitigation: '积极拓展新客户，逐步降低单一客户依赖度',
            },
            {
                category: '原材料价格',
                description: '原材料价格波动风险：核心零部件和原材料价格波动可能影响公司毛利率',
                severity: '中等',
                source_quote: '原材料价格波动',
                mitigation: '建立多元化供应商体系，推行长期采购协议锁定价格',
            },
            {
                category: '研发投入',
                description: '研发投入回报周期较长风险：公司持续加大研发投入，但研发成果转化存在不确定性',
                severity: '低',
                source_quote: '研发投入回报周期较长',
                mitigation: '优化研发项目管理，加强技术成果商业化转化能力',
            },
            {
                category: '应收账款',
                description: '应收账款回款压力增加风险：业务扩张导致应收账款规模上升，需关注回款情况',
                severity: '中等',
                source_quote: '应收账款回款压力增加',
                mitigation: '加强应收账款管理，优化客户信用评估体系',
            },
        ],
        risk_score: {
            score: 32,
            grade: '中等风险',
            factors: [
                { detail: '资产负债率 39.16%，负债水平可控' },
                { detail: '存在 5 项风险提示，其中 4 项为中等风险' },
                { detail: '管理层变动 1 起，稳定性一般' },
                { detail: '营收和利润增长强劲，对冲部分风险' },
                { detail: '应收账款规模上升，需持续关注现金流' },
            ],
        },
        final_report: `# 某某科技股份有限公司 2024 年报分析报告

## 一、公司概况

某某科技股份有限公司（688XXX）是一家专注于智能制造设备、工业软件和数据服务的科创板上市公司。公司总部位于上海张江高科技园区。2024 年度，公司整体经营情况良好，营业收入和净利润均实现强劲增长。

## 二、财务业绩分析

### 核心财务数据

- **营业收入**：12.80 亿元（同比增长 25.49%）
- **净利润**：1.35 亿元（同比增长 42.11%）
- **总资产**：28.60 亿元（同比增长 11.55%）
- **净资产**：17.40 亿元
- **经营活动现金流**：1.05 亿元

### 营收与利润趋势

2024 年公司营收增速远超行业平均水平（约 10%），净利润增速高达 42.11%，显著高于营收增速。这表明公司盈利结构持续优化，规模效应逐步显现。毛利润达到 4.10 亿元，毛利率 32.03%，较上年有所提升。

## 三、财务指标综合解读

### 偿债能力
- **资产负债率为 39.16%**，处于健康水平（< 60% 为良好），且较上年的 42.53% 进一步下降，说明公司资本结构持续优化。
- **流动比率为 1.85**，接近 2.0 安全线，短期偿债能力较好。

### 盈利能力
- **净利率 10.55%**，高于 5% 的基准线，盈利能力良好。
- **ROE 为 7.76%**，处于中等水平（优秀标准 > 10%）。杜邦分析显示，ROE 主要受资产周转率（0.45）偏低拖累。

### 成长性
- **营收增长率 25.49%**，**净利润增长率 42.11%**，双高增长态势明显，成长动力强劲。
- 总资产和净资产增长率均在 8-12% 之间，资产结构稳定扩张。

## 四、风险提示

根据年报披露内容及财务指标分析，公司面临以下主要风险：

1. **市场竞争风险**：智能制造行业参与者众多，竞争压力持续增加。
2. **客户集中度风险**：收入依赖少数大客户，客户流失可能产生较大影响。
3. **应收账款管理风险**：业务快速扩张带来应收账款规模上升，需关注坏账风险。
4. **原材料价格波动**：核心零部件价格波动可能影响毛利率稳定性。
5. **研发转化风险**：高研发投入下，成果转化周期存在不确定性。

综合财务健康评分为 **68 分（良好）**，风险评分为 **32 分（中等风险）**。

## 五、综合评估与建议

总体而言，某某科技 2024 年度经营表现优异，营收和利润均实现高速增长，财务结构稳健，偿债能力良好。但需关注以下方面：

1. **提升资产周转效率**：当前资产周转率仅 0.45，通过优化资产结构、加速存货和应收账款周转可有效提升 ROE。
2. **加强风险管理**：针对应收账款和客户集中度问题，建立更完善的风险预警和管理机制。
3. **保持研发投入效率**：在持续加大研发投入的同时，注重研发成果的商业化转化效率。

**综合评级：良好（推荐关注）**`,
        chart_data: {
            comparison: {
                has_data: true,
                labels: ['营业收入', '净利润', '总资产', '总负债', '净资产', '毛利润', '经营现金流'],
                current: [12.80, 1.35, 28.60, 11.20, 17.40, 4.10, 1.05],
                previous: [10.20, 0.95, 25.63, 10.90, 14.73, 3.15, 0.82],
            },
            profitability: {
                has_data: true,
                labels: ['毛利率', '净利率', '营业利润率', 'ROE', 'ROA'],
                current: [32.03, 10.55, 14.22, 7.76, 4.72],
                previous: [30.85, 9.31, 12.65, 5.46, 3.32],
            },
            growth: {
                has_data: true,
                labels: ['营收增长率', '净利润增长率', '总资产增长率', '净资产增长率'],
                values: [25.49, 42.11, 11.55, 8.52],
            },
            risk_score: 68,
            risk_grade: '良好',
        },
        workflow_steps: [
            { step: 0, status: 'completed', message: '收到文本输入，共 1,200 字符', duration_ms: 300 },
            { step: 1, status: 'completed', message: '文本解析完成，识别为年报正文内容', duration_ms: 500 },
            { step: 2, status: 'completed', message: 'qwen-plus 完成信息理解，提取关键语义', duration_ms: 800 },
            { step: 3, status: 'completed', message: '结构化抽取完成', duration_ms: 600, is_python_calculated: false },
            { step: 4, status: 'completed', message: 'Python 工具计算完成：8 大财务指标', duration_ms: 500, is_python_calculated: true },
            { step: 5, status: 'completed', message: 'finance_kb.md 知识库已加载', duration_ms: 400 },
            { step: 6, status: 'completed', message: '综合报告生成完成', duration_ms: 700 },
            { step: 7, status: 'completed', message: '图表渲染完成，结果已就绪', duration_ms: 300 },
        ],
    };
}

// ============================================================
// 结果渲染（主入口）
// ============================================================
function renderResults(result) {
    try {
        // 更新工作流步骤
        updateWorkflowSteps(result.workflow_steps);

        // 公司信息
        if (result.company_info) {
            renderCompanyInfo(result.company_info);
        }

        // 财务指标表格
        if (result.financial_ratios) {
            renderFinancialRatios(result.financial_ratios);
        }

        // 八大关键指标
        if (result.financial_ratios && result.financial_ratios.key_ratios) {
            renderKeyRatios(result.financial_ratios.key_ratios);
        }

        // 管理层变动
        if (result.management_changes && result.management_changes.changes && result.management_changes.changes.length > 0) {
            renderManagementChanges(result.management_changes);
        }

        // 风险分析
        if (result.risk_items && result.risk_items.length > 0) {
            renderRiskAnalysis(result);
        }

        // 最终报告（带 GitHub Pages 提示）
        if (result.final_report) {
            renderFinalReport(result.final_report);
        }

        // 图表
        if (result.chart_data) {
            setTimeout(() => renderCharts(result.chart_data, result.financial_data), 300);
        }

        // 在结果区域顶部插入静态版提示
        insertResultNotice();

        // 显示结果区域
        els.resultsContainer.style.display = '';
        els.resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (e) {
        console.error('渲染结果时出错:', e);
        showError('渲染分析结果时出错: ' + e.message);
    }
}

/**
 * 在结果区域顶部插入 GitHub Pages 静态版提示
 */
function insertResultNotice() {
    // 检查是否已存在
    if (document.getElementById('resultGhPagesNotice')) return;

    const noticeEl = document.createElement('div');
    noticeEl.id = 'resultGhPagesNotice';
    noticeEl.className = 'card';
    noticeEl.style.cssText = 'border-left:4px solid #f59e0b;background:linear-gradient(135deg,#fffbeb,#fef3c7);margin-bottom:20px;';
    noticeEl.innerHTML = `
        <div style="display:flex;align-items:center;gap:10px;">
            <span style="font-size:22px;">📢</span>
            <div>
                <strong style="color:#b45309;">当前页面为 GitHub Pages 静态展示版</strong>
                <p style="margin:4px 0 0 0;font-size:14px;color:#92400e;">
                    以上分析结果为内置模拟数据。完整模型调用、PDF/图片上传分析功能请运行源码中的 FastAPI 后端。
                </p>
            </div>
        </div>
    `;
    els.resultsContainer.insertBefore(noticeEl, els.resultsContainer.firstChild);
}

// ============================================================
// 公司信息渲染
// ============================================================
function renderCompanyInfo(info) {
    if (!info) return;

    const safe = (val) => val != null ? escapeHtml(String(val)) : '';

    const fields = [
        { key: 'company_name', label: '公司全称' },
        { key: 'stock_code', label: '股票代码' },
        { key: 'stock_exchange', label: '上市交易所' },
        { key: 'industry', label: '所属行业' },
        { key: 'fiscal_year', label: '年报年份' },
        { key: 'main_business', label: '主营业务' },
        { key: 'registered_address', label: '注册地址' },
        { key: 'legal_representative', label: '法定代表人' },
        { key: 'board_secretary', label: '董事会秘书' },
    ];

    els.companyInfoGrid.innerHTML = fields.map(f => {
        const val = info[f.key];
        if (val == null || val === '') return '';
        return `<div class="info-item">
            <span class="info-label">${f.label}</span>
            <span class="info-value">${safe(val)}</span>
        </div>`;
    }).filter(Boolean).join('');

    if (!els.companyInfoGrid.innerHTML.trim()) {
        els.companyInfoGrid.innerHTML = '<p style="color:var(--text-secondary);">公司信息未能提取，请检查输入文本</p>';
    }
}

// ============================================================
// 财务指标表格渲染
// ============================================================
function renderFinancialRatios(ratios) {
    if (!ratios) return;

    // 偿债能力指标
    const liquidityTbody = getTbody('liquidityTable');
    if (liquidityTbody) {
        renderRatioTable(liquidityTbody, [
            {
                name: '流动比率',
                formula: '流动资产 / 流动负债',
                current: ratios.liquidity_ratios?.current_ratio?.value,
                previous: ratios.liquidity_ratios?.current_ratio?.previous,
                benchmark: ratios.liquidity_ratios?.current_ratio?.benchmark || '> 2.0',
            },
            {
                name: '速动比率',
                formula: '速动资产 / 流动负债',
                current: ratios.liquidity_ratios?.quick_ratio?.value,
                previous: ratios.liquidity_ratios?.quick_ratio?.previous,
                benchmark: ratios.liquidity_ratios?.quick_ratio?.benchmark || '> 1.0',
            },
            {
                name: '资产负债率',
                formula: '总负债 / 总资产 × 100%',
                current: ratios.solvency_ratios?.debt_to_asset_ratio?.value,
                previous: ratios.solvency_ratios?.debt_to_asset_ratio?.previous,
                benchmark: ratios.solvency_ratios?.debt_to_asset_ratio?.benchmark || '< 60%',
                unit: '%',
            },
            {
                name: '产权比率',
                formula: '总负债 / 股东权益 × 100%',
                current: ratios.solvency_ratios?.debt_to_equity_ratio?.value,
                previous: ratios.solvency_ratios?.debt_to_equity_ratio?.previous,
                benchmark: ratios.solvency_ratios?.debt_to_equity_ratio?.benchmark || '< 100%',
                unit: '%',
            },
        ]);
    }

    // 盈利能力指标
    const profitabilityTbody = getTbody('profitabilityTable');
    if (profitabilityTbody) {
        renderRatioTable(profitabilityTbody, [
            {
                name: '毛利率',
                formula: '毛利润 / 营业收入 × 100%',
                current: ratios.profitability_ratios?.gross_margin?.value,
                previous: ratios.profitability_ratios?.gross_margin?.previous,
                benchmark: ratios.profitability_ratios?.gross_margin?.benchmark || '行业差异大',
                unit: '%',
            },
            {
                name: '净利率',
                formula: '净利润 / 营业收入 × 100%',
                current: ratios.profitability_ratios?.net_margin?.value,
                previous: ratios.profitability_ratios?.net_margin?.previous,
                benchmark: ratios.profitability_ratios?.net_margin?.benchmark || '> 5%',
                unit: '%',
            },
            {
                name: '营业利润率',
                formula: '营业利润 / 营业收入 × 100%',
                current: ratios.profitability_ratios?.operating_margin?.value,
                previous: ratios.profitability_ratios?.operating_margin?.previous,
                benchmark: ratios.profitability_ratios?.operating_margin?.benchmark || '越高越好',
                unit: '%',
            },
            {
                name: 'ROE（净资产收益率）',
                formula: '净利润 / 股东权益 × 100%',
                current: ratios.profitability_ratios?.roe?.value,
                previous: ratios.profitability_ratios?.roe?.previous,
                benchmark: ratios.profitability_ratios?.roe?.benchmark || '> 10% 优秀',
                unit: '%',
            },
            {
                name: 'ROA（总资产收益率）',
                formula: '净利润 / 总资产 × 100%',
                current: ratios.profitability_ratios?.roa?.value,
                previous: ratios.profitability_ratios?.roa?.previous,
                benchmark: ratios.profitability_ratios?.roa?.benchmark || '> 5%',
                unit: '%',
            },
        ]);
    }

    // 成长性指标
    const growthTbody = getTbody('growthTable');
    if (growthTbody) {
        renderRatioTable(growthTbody, [
            {
                name: '营收增长率',
                formula: '(当期-上期) / |上期| × 100%',
                current: ratios.growth_rates?.revenue_growth?.value,
                previous: null,
                benchmark: ratios.growth_rates?.revenue_growth?.benchmark || '> 10%',
                unit: '%',
                hidePrevious: true,
            },
            {
                name: '净利润增长率',
                formula: '(当期-上期) / |上期| × 100%',
                current: ratios.growth_rates?.net_profit_growth?.value,
                previous: null,
                benchmark: ratios.growth_rates?.net_profit_growth?.benchmark || '> 10%',
                unit: '%',
                hidePrevious: true,
            },
            {
                name: '总资产增长率',
                formula: '(当期-上期) / |上期| × 100%',
                current: ratios.growth_rates?.total_asset_growth?.value,
                previous: null,
                benchmark: ratios.growth_rates?.total_asset_growth?.benchmark || '适度为佳',
                unit: '%',
                hidePrevious: true,
            },
            {
                name: '股东权益增长率',
                formula: '(当期-上期) / |上期| × 100%',
                current: ratios.growth_rates?.equity_growth?.value,
                previous: null,
                benchmark: ratios.growth_rates?.equity_growth?.benchmark || '越高越好',
                unit: '%',
                hidePrevious: true,
            },
        ]);
    }

    // 杜邦分析
    if (ratios.dupont_analysis && els.dupontBox) {
        const dupont = ratios.dupont_analysis;
        els.dupontBox.innerHTML = `
            <div class="dupont-formula">🔍 杜邦分析：ROE = 净利率 × 资产周转率 × 权益乘数</div>
            <div class="dupont-breakdown">
                <div class="dupont-item">
                    <div class="val">${dupont.net_margin != null ? dupont.net_margin + '%' : 'N/A'}</div>
                    <div class="label">净利率</div>
                </div>
                <div class="dupont-operator">×</div>
                <div class="dupont-item">
                    <div class="val">${dupont.asset_turnover != null ? dupont.asset_turnover : 'N/A'}</div>
                    <div class="label">资产周转率</div>
                </div>
                <div class="dupont-operator">×</div>
                <div class="dupont-item">
                    <div class="val">${dupont.equity_multiplier != null ? dupont.equity_multiplier : 'N/A'}</div>
                    <div class="label">权益乘数</div>
                </div>
                <div class="dupont-operator">=</div>
                <div class="dupont-item">
                    <div class="val">${dupont.roe_dupont != null ? dupont.roe_dupont + '%' : 'N/A'}</div>
                    <div class="label">ROE</div>
                </div>
            </div>
            <div style="margin-top:14px;color:var(--text-secondary);font-size:13px;">${dupont.interpretation || ''}</div>
        `;
    }

    // 健康评分
    if (ratios.health_score && els.dupontBox) {
        const hs = ratios.health_score;
        const details = (hs.details || []).map(d => `<li>${escapeHtml(String(d))}</li>`).join('');
        const gradeColors = {
            '优秀': 'var(--success)',
            '良好': '#3b82f6',
            '一般': 'var(--warning)',
            '较差': '#f97316',
            '危险': 'var(--danger)',
        };
        const color = gradeColors[hs.grade] || 'var(--text-secondary)';
        els.dupontBox.innerHTML += `
            <div style="margin-top:20px;padding-top:16px;border-top:1px solid var(--border);">
                <div style="font-size:18px;font-weight:700;margin-bottom:8px;">
                    综合财务健康评分：
                    <span style="color:${color};font-size:28px;">${hs.score}</span>/100
                    <span style="color:${color};">（${hs.grade}）</span>
                </div>
                <ul style="list-style:none;padding:0;font-size:13px;color:var(--text-secondary);">${details}</ul>
            </div>
        `;
    }
}

// ============================================================
// 八大关键指标渲染
// ============================================================
function renderKeyRatios(keyRatios) {
    if (!keyRatios || !keyRatios.items) return;

    const container = $('#keyRatiosSection');
    if (!container) return;

    container.style.display = '';

    const tbody = getTbody('keyRatiosTable');
    if (!tbody) return;

    const items = keyRatios.items || [];
    tbody.innerHTML = items.map(it => {
        const valDisplay = it.display || 'N/A';
        const valClass = it.value != null ? '' : 'value-na';
        return `<tr>
            <td><strong>${escapeHtml(it.name || '')}</strong></td>
            <td class="${valClass}">${valDisplay}</td>
            <td style="font-size:12px;color:var(--text-secondary);">${escapeHtml(it.formula || '')}</td>
            <td style="font-size:12px;color:var(--text-secondary);">${escapeHtml(it.benchmark || '')}</td>
            <td style="font-size:13px;">${escapeHtml(it.interpretation || '')}</td>
        </tr>`;
    }).join('');
}

function renderRatioTable(tbody, rows) {
    if (!tbody) return;

    tbody.innerHTML = rows.map(r => {
        const curVal = formatNum(r.current, r.unit);
        const prevCol = r.hidePrevious ? '' : `<td>${formatNum(r.previous, r.unit)}</td>`;
        return `<tr>
            <td><strong>${r.name}</strong></td>
            <td style="font-size:12px;color:var(--text-secondary);">${r.formula}</td>
            <td>${curVal}</td>
            ${prevCol}
            <td style="font-size:12px;color:var(--text-secondary);">${r.benchmark}</td>
        </tr>`;
    }).join('');
}

function formatNum(val, unit) {
    if (val == null || val === undefined) return '<span class="value-na">N/A</span>';
    const num = Number(val);
    if (isNaN(num)) return String(val);
    if (unit === '%') return num.toFixed(2) + '%';
    if (Math.abs(num) >= 1e8) return (num / 1e8).toFixed(2) + ' 亿';
    if (Math.abs(num) >= 1e4) return (num / 1e4).toFixed(2) + ' 万';
    return num.toLocaleString('zh-CN', { maximumFractionDigits: 2 });
}

// ============================================================
// 管理层变动渲染
// ============================================================
function renderManagementChanges(mgmt) {
    els.mgmtSection.style.display = '';
    let html = '';
    if (mgmt.changes && mgmt.changes.length > 0) {
        html += mgmt.changes.map(c => `
            <div class="mgmt-change-item">
                <div class="mgmt-change-pos">${escapeHtml(c.position || '未知职务')}</div>
                <div class="mgmt-change-detail">
                    <div>${escapeHtml(c.previous_person || '?')} → ${escapeHtml(c.new_person || '?')}</div>
                    <div style="font-size:13px;color:var(--text-secondary);margin-top:2px;">${escapeHtml(c.reason || '')}</div>
                    <div style="font-size:13px;color:var(--primary-dark);margin-top:2px;">影响：${escapeHtml(c.impact || '暂无评估')}</div>
                </div>
                <div class="mgmt-change-date">${escapeHtml(c.change_date || '')}</div>
            </div>
        `).join('');
    } else {
        html = '<p style="color:var(--text-secondary);">未发现重大管理层变动</p>';
    }
    if (mgmt.summary) {
        html += `<p style="margin-top:12px;font-size:14px;color:var(--text-secondary);"><strong>综合评价：</strong>${escapeHtml(mgmt.summary)}</p>`;
    }
    els.mgmtContent.innerHTML = html;
}

// ============================================================
// 风险分析渲染
// ============================================================
function renderRiskAnalysis(result) {
    els.riskSection.style.display = '';

    const rs = result.risk_score || {};
    const score = rs.score != null ? rs.score : 0;
    const grade = rs.grade || '未知';
    let levelClass = 'low';
    if (score >= 60) levelClass = 'critical';
    else if (score >= 40) levelClass = 'high';
    else if (score >= 20) levelClass = 'medium';

    const factors = (rs.factors || []).map(f =>
        `<div style="font-size:13px;margin-bottom:4px;">• ${escapeHtml(f.detail || '')}</div>`
    ).join('');

    els.riskScoreBadge.className = `risk-score-badge ${levelClass}`;
    els.riskScoreBadge.innerHTML = `
        <div class="risk-score-number ${levelClass}">${score}</div>
        <div class="risk-score-info">
            <div class="risk-score-grade">风险等级：${grade}</div>
            <div class="risk-score-detail">综合财务指标、风险项目和管理层稳定性评估</div>
            ${factors}
        </div>
    `;

    const items = result.risk_items || [];
    els.riskCards.innerHTML = items.map(r => {
        const sevClass = (r.severity || '').includes('高') ? 'high' :
                         (r.severity || '').includes('中') ? 'medium' : 'low';
        return `
            <div class="risk-card">
                <div class="risk-card-header">
                    <span class="risk-card-category">${escapeHtml(r.category || '未分类')}</span>
                    <span class="risk-severity ${sevClass}">${escapeHtml(r.severity || '未知')}</span>
                </div>
                <div class="risk-card-desc">${escapeHtml(r.description || '')}</div>
                ${r.source_quote ? `<div class="risk-card-quote">📌 ${escapeHtml(r.source_quote)}</div>` : ''}
                ${r.mitigation ? `<div class="risk-card-mitigation">🛡️ 应对措施：${escapeHtml(r.mitigation)}</div>` : ''}
            </div>
        `;
    }).join('');

    if (items.length === 0) {
        els.riskCards.innerHTML = '<p style="color:var(--text-secondary);">未识别到明显风险</p>';
    }
}

// ============================================================
// 最终报告渲染
// ============================================================
function renderFinalReport(report) {
    els.reportSection.style.display = '';

    if (!report || (typeof report === 'string' && !report.trim())) {
        els.reportContent.innerHTML = '<p style="color:var(--text-secondary);">报告内容为空</p>';
        return;
    }

    let text = report;

    if (typeof text === 'object') {
        text = text.report || text.final_report || text.content || JSON.stringify(text);
    }

    if (typeof text === 'string') {
        if (text.trim().startsWith('{')) {
            try {
                const obj = JSON.parse(text);
                if (obj && typeof obj === 'object') {
                    const extracted = obj.report || obj.final_report || obj.content;
                    if (extracted && typeof extracted === 'string' && extracted.length > 50) {
                        text = extracted;
                    }
                }
            } catch (e) {
                // 不是合法 JSON，保持原样
            }
        }
        text = text.replace(/\\n/g, '\n').replace(/\\t/g, '\t');
    }

    if (typeof text !== 'string') {
        text = String(text);
    }

    els.reportContent.innerHTML = renderMarkdown(text);
}

// ============================================================
// Markdown → HTML 渲染器
// ============================================================
function renderMarkdown(md) {
    if (!md) return '';

    const lines = md.split('\n');
    let html = '';
    let inList = false;
    let listType = '';

    for (let i = 0; i < lines.length; i++) {
        let line = lines[i];

        if (!line.trim()) {
            if (inList) {
                html += listType === 'ul' ? '</ul>' : '</ol>';
                inList = false;
                listType = '';
            }
            continue;
        }

        let m = line.match(/^#### (.+)$/);
        if (m) { html += '<h4>' + processInline(m[1]) + '</h4>'; continue; }
        m = line.match(/^### (.+)$/);
        if (m) { html += '<h3>' + processInline(m[1]) + '</h3>'; continue; }
        m = line.match(/^## (.+)$/);
        if (m) { html += '<h2>' + processInline(m[1]) + '</h2>'; continue; }
        m = line.match(/^# (.+)$/);
        if (m) { html += '<h1>' + processInline(m[1]) + '</h1>'; continue; }

        m = line.match(/^[\-\*]\s+(.+)$/);
        if (m) {
            if (!inList || listType !== 'ul') {
                if (inList) html += listType === 'ul' ? '</ul>' : '</ol>';
                html += '<ul>';
                inList = true;
                listType = 'ul';
            }
            html += '<li>' + processInline(m[1]) + '</li>';
            continue;
        }

        m = line.match(/^\d+[\.\)]\s*(.+)$/);
        if (m) {
            if (!inList || listType !== 'ol') {
                if (inList) html += listType === 'ul' ? '</ul>' : '</ol>';
                html += '<ol>';
                inList = true;
                listType = 'ol';
            }
            html += '<li>' + processInline(m[1]) + '</li>';
            continue;
        }

        m = line.match(/^>\s*(.+)$/);
        if (m) {
            if (inList) {
                html += listType === 'ul' ? '</ul>' : '</ol>';
                inList = false;
                listType = '';
            }
            html += '<blockquote>' + processInline(m[1]) + '</blockquote>';
            continue;
        }

        if (line.match(/^[\-\*_]{3,}$/)) {
            if (inList) {
                html += listType === 'ul' ? '</ul>' : '</ol>';
                inList = false;
                listType = '';
            }
            html += '<hr>';
            continue;
        }

        if (inList) {
            html += listType === 'ul' ? '</ul>' : '</ol>';
            inList = false;
            listType = '';
        }
        html += '<p>' + processInline(line) + '</p>';
    }

    if (inList) {
        html += listType === 'ul' ? '</ul>' : '</ol>';
    }

    return html;
}

function processInline(text) {
    let result = escapeHtml(text);
    result = result.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    result = result.replace(/\*(.+?)\*/g, '<em>$1</em>');
    result = result.replace(/`([^`]+)`/g, '<code>$1</code>');
    return result;
}

// ============================================================
// 图表渲染 (Chart.js)
// ============================================================
function renderCharts(chartData, financialData) {
    Object.values(state.charts).forEach(c => { try { c.destroy(); } catch(e) {} });
    state.charts = {};

    if (!chartData) return;

    // 关键指标对比柱状图
    if (chartData.comparison && chartData.comparison.has_data) {
        const ctx = document.getElementById('comparisonChart');
        if (ctx) {
            const d = chartData.comparison;
            const cur = (d.current || []).map(v => v != null ? v : null);
            const prev = (d.previous || []).map(v => v != null ? v : null);
            state.charts.comparison = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: d.labels || [],
                    datasets: [
                        { label: '当年（亿元）', data: cur, backgroundColor: 'rgba(37,99,235,0.8)', borderRadius: 6 },
                        { label: '上年（亿元）', data: prev, backgroundColor: 'rgba(148,163,184,0.6)', borderRadius: 6 },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: 'bottom' } },
                    scales: { y: { beginAtZero: true, ticks: { callback: v => v + '亿' } } },
                },
            });
        }
    }

    // 盈利能力对比
    if (chartData.profitability && chartData.profitability.has_data) {
        const ctx = document.getElementById('profitChart');
        if (ctx) {
            const d = chartData.profitability;
            const cur = (d.current || []).map(v => v != null ? v : null);
            const prev = (d.previous || []).map(v => v != null ? v : null);
            state.charts.profit = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: d.labels || [],
                    datasets: [
                        { label: '当年 (%)', data: cur, backgroundColor: 'rgba(16,185,129,0.7)', borderRadius: 6 },
                        { label: '上年 (%)', data: prev, backgroundColor: 'rgba(148,163,184,0.5)', borderRadius: 6 },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: 'bottom' } },
                    scales: { y: { beginAtZero: true, ticks: { callback: v => v + '%' } } },
                },
            });
        }
    }

    // 增长率
    if (chartData.growth && chartData.growth.has_data) {
        const ctx = document.getElementById('growthChart');
        if (ctx) {
            const d = chartData.growth;
            const vals = (d.values || []).map(v => v != null ? v : null);
            const colors = vals.map(v => v != null && v >= 0 ? 'rgba(16,185,129,0.7)' : 'rgba(239,68,68,0.7)');
            state.charts.growth = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: d.labels || [],
                    datasets: [{ label: '增长率 (%)', data: vals, backgroundColor: colors, borderRadius: 6 }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: { y: { ticks: { callback: v => v + '%' } } },
                },
            });
        }
    }

    // 风险仪表盘
    if (chartData.risk_score != null) {
        const ctx = document.getElementById('riskGauge');
        if (ctx) {
            const score = chartData.risk_score;
            const grade = chartData.risk_grade || '';
            state.charts.gauge = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    datasets: [{
                        data: [score, 100 - score],
                        backgroundColor: [getRiskColor(score), '#e2e8f0'],
                        borderWidth: 0,
                        circumference: 270,
                        rotation: 225,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: '75%',
                    plugins: {
                        legend: { display: false },
                        tooltip: { enabled: false },
                    },
                },
                plugins: [{
                    id: 'gaugeText',
                    afterDraw(chart) {
                        const { ctx, chartArea: { width, height } } = chart;
                        ctx.save();
                        ctx.font = 'bold 36px -apple-system, sans-serif';
                        ctx.fillStyle = getRiskColor(score);
                        ctx.textAlign = 'center';
                        ctx.textBaseline = 'middle';
                        ctx.fillText(score, width / 2, height / 2 - 8);
                        ctx.font = '14px -apple-system, sans-serif';
                        ctx.fillStyle = '#64748b';
                        ctx.fillText(grade, width / 2, height / 2 + 24);
                        ctx.restore();
                    },
                }],
            });
        }
    }
}

function getRiskColor(score) {
    if (score >= 80) return '#ef4444';
    if (score >= 60) return '#f97316';
    if (score >= 40) return '#f59e0b';
    if (score >= 20) return '#3b82f6';
    return '#10b981';
}

// ============================================================
// 工作流步骤更新
// ============================================================
function updateWorkflowSteps(steps) {
    if (!steps || steps.length === 0) return;

    steps.forEach((s) => {
        const stepEl = document.getElementById(`step-${s.step}`);
        if (!stepEl) return;

        const indicator = stepEl.querySelector('.step-indicator');
        const message = stepEl.querySelector('.step-message');

        indicator.className = 'step-indicator ' + s.status;
        if (s.status === 'completed') {
            indicator.textContent = '✓';
        } else if (s.status === 'error') {
            indicator.textContent = '✗';
        } else if (s.status === 'running') {
            indicator.textContent = '●';
        }

        let msgHtml = s.message;
        if (s.is_python_calculated) {
            msgHtml += ' <span class="step-badge python">Python本地计算</span>';
        }
        if (s.duration_ms) {
            msgHtml += ` <span class="step-duration">(${(s.duration_ms / 1000).toFixed(1)}s)</span>`;
        }
        message.innerHTML = msgHtml;

        const totalSteps = 8;
        const completedSteps = steps.filter(st => st.status === 'completed').length;
        els.progressFill.style.width = (completedSteps / totalSteps * 100) + '%';
        els.progressText.textContent = `已完成 ${completedSteps}/${totalSteps} 步（静态展示版模拟数据）`;

        if (completedSteps === totalSteps) {
            els.progressText.textContent = '✅ 分析完成！（静态展示版模拟数据）';
        }
    });
}

// ============================================================
// 工具函数
// ============================================================
function showError(msg) {
    els.errorMessage.textContent = '❌ ' + msg;
    els.errorMessage.style.display = '';
    els.errorMessage.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function showInfo(msg) {
    els.infoMessage.textContent = 'ℹ️ ' + msg;
    els.infoMessage.style.display = '';
    els.infoMessage.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function hideMessages() {
    els.errorMessage.style.display = 'none';
    els.infoMessage.style.display = 'none';
}

function resetResults() {
    els.resultsContainer.style.display = 'none';
    // 移除之前的结果提示
    const prevNotice = document.getElementById('resultGhPagesNotice');
    if (prevNotice) prevNotice.remove();
    if (els.companyInfoGrid) els.companyInfoGrid.innerHTML = '';
    const liqTb = getTbody('liquidityTable');
    if (liqTb) liqTb.innerHTML = '';
    const profTb = getTbody('profitabilityTable');
    if (profTb) profTb.innerHTML = '';
    const growTb = getTbody('growthTable');
    if (growTb) growTb.innerHTML = '';
    if (els.dupontBox) els.dupontBox.innerHTML = '';
    const keyTbody = getTbody('keyRatiosTable');
    if (keyTbody) keyTbody.innerHTML = '';
    const keySection = $('#keyRatiosSection');
    if (keySection) keySection.style.display = 'none';
    if (els.mgmtSection) els.mgmtSection.style.display = 'none';
    if (els.mgmtContent) els.mgmtContent.innerHTML = '';
    if (els.riskSection) els.riskSection.style.display = 'none';
    if (els.riskScoreBadge) els.riskScoreBadge.innerHTML = '';
    if (els.riskCards) els.riskCards.innerHTML = '';
    if (els.reportSection) els.reportSection.style.display = 'none';
    if (els.reportContent) els.reportContent.innerHTML = '';
    Object.values(state.charts).forEach(c => { try { c.destroy(); } catch(e) {} });
    state.charts = {};
}

function clearAll() {
    els.textInput.value = '';
    state.selectedFile = null;
    els.fileInput.value = '';
    els.fileInfo.style.display = 'none';
    els.uploadArea.style.display = '';
    hideMessages();
    resetResults();
    els.workflowSection.style.display = 'none';
}

function escapeHtml(str) {
    if (str == null) return '';
    const div = document.createElement('div');
    div.textContent = String(str);
    return div.innerHTML;
}

// ============================================================
// 示例数据加载
// ============================================================
function loadSample() {
    els.textInput.value = SAMPLE_REPORT.trim();
    const textTab = document.querySelector('.tab-btn[data-tab="text"]');
    if (textTab) textTab.click();
    showInfo('示例年报已加载，点击"开始分析"即可体验（静态展示版将展示内置模拟分析结果）');
}

const SAMPLE_REPORT = `
某某科技股份有限公司2024年年度报告显示，公司主营业务为智能制造设备、工业软件和数据服务。公司所属行业为智能制造与工业软件行业。2024年度公司实现营业收入12.80亿元，2023年度公司实现营业收入10.20亿元，营业收入同比增长25.49%。2024年度公司实现归属于母公司股东的净利润1.35亿元，2023年度公司实现归属于母公司股东的净利润0.95亿元，净利润同比增长42.11%。2024年末公司总资产为28.60亿元，总负债为11.20亿元，所有者权益为17.40亿元。2024年度公司实现毛利润4.10亿元，经营活动产生的现金流量净额为1.05亿元。

报告期内，公司持续加大工业智能化平台研发投入，新增多个智能制造项目订单。公司管理层方面，原财务负责人因个人原因离任，公司聘任新的财务负责人。公司在年报中提示，未来可能面临市场竞争加剧、客户集中度较高、原材料价格波动、研发投入回报周期较长、应收账款回款压力增加等风险。

公司董事会认为，2024年度公司整体经营情况良好，营业收入和净利润保持增长，但由于业务扩张速度较快，应收账款规模有所上升，后续需要关注现金流回款情况和负债水平变化。
`;
