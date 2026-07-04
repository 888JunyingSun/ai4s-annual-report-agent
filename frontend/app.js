/**
 * AI4S 年报分析智能体 - 前端交互逻辑
 */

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
    checkHealth();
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
// 健康检查
// ============================================================
async function checkHealth() {
    try {
        const resp = await fetch('/api/health');
        const data = await resp.json();
        if (data.status === 'ok') {
            console.log('后端服务正常，模型:', data.model);
        }
    } catch (e) {
        console.warn('后端服务未连接:', e.message);
    }
}

// ============================================================
// 开始分析
// ============================================================
async function startAnalysis() {
    if (state.isAnalyzing) return;

    if (state.mode === 'text') {
        const text = els.textInput.value.trim();
        if (text.length < 100) {
            showError(`请输入至少 100 字的年报文本（当前 ${text.length} 字）`);
            return;
        }
    } else {
        if (!state.selectedFile) {
            showError('请选择要上传的文件');
            return;
        }
    }

    state.isAnalyzing = true;
    els.btnAnalyze.disabled = true;
    els.btnAnalyze.innerHTML = '<span class="spinner"></span> 分析中...';
    hideMessages();
    resetResults();
    showWorkflow();

    try {
        let result;
        if (state.mode === 'text') {
            result = await analyzeText(els.textInput.value.trim());
        } else {
            result = await analyzeFile(state.selectedFile);
        }
        renderResults(result);
    } catch (e) {
        showError(e.message || '分析请求失败，请检查后端服务是否正常运行');
        els.workflowSection.style.display = 'none';
    } finally {
        state.isAnalyzing = false;
        els.btnAnalyze.disabled = false;
        els.btnAnalyze.innerHTML = '<span class="btn-icon">🔍</span> 开始分析';
    }
}

// ============================================================
// API 调用
// ============================================================
async function analyzeText(text) {
    const resp = await fetch('/api/analyze-text', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
    });
    if (!resp.ok) {
        const err = await resp.json();
        throw new Error(err.detail || `请求失败 (${resp.status})`);
    }
    return resp.json();
}

async function analyzeFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    const resp = await fetch('/api/analyze-file', {
        method: 'POST',
        body: formData,
    });
    if (!resp.ok) {
        const err = await resp.json();
        throw new Error(err.detail || `请求失败 (${resp.status})`);
    }
    return resp.json();
}

// ============================================================
// 工作流展示
// ============================================================
function showWorkflow() {
    els.workflowSection.style.display = '';
    els.workflowSteps.innerHTML = '';
    els.progressFill.style.width = '0%';
    els.progressText.textContent = '准备启动 Agent 工作流...';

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
        els.progressText.textContent = `已完成 ${completedSteps}/${totalSteps} 步`;

        if (completedSteps === totalSteps) {
            els.progressText.textContent = '✅ 分析完成！';
        }
    });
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

        // 最终报告
        if (result.final_report) {
            renderFinalReport(result.final_report);
        }

        // 图表
        if (result.chart_data) {
            setTimeout(() => renderCharts(result.chart_data, result.financial_data), 300);
        }

        // 显示结果区域
        els.resultsContainer.style.display = '';
        els.resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (e) {
        console.error('渲染结果时出错:', e);
        showError('渲染分析结果时出错: ' + e.message);
    }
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
        { key: 'contact_phone', label: '联系电话' },
        { key: 'website', label: '公司网址' },
    ];

    els.companyInfoGrid.innerHTML = fields.map(f => {
        const val = info[f.key];
        if (val == null || val === '') return '';
        return `<div class="info-item">
            <span class="info-label">${f.label}</span>
            <span class="info-value">${safe(val)}</span>
        </div>`;
    }).filter(Boolean).join('');

    // 如果没有有效信息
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
// 最终报告渲染（关键修复）
// ============================================================
function renderFinalReport(report) {
    els.reportSection.style.display = '';

    // 防护：如果报告为空
    if (!report || (typeof report === 'string' && !report.trim())) {
        els.reportContent.innerHTML = '<p style="color:var(--text-secondary);">报告内容为空</p>';
        return;
    }

    let text = report;

    // ---- 关键修复：检测 JSON 包装 ----
    if (typeof text === 'object') {
        // 如果是对象，尝试提取字段
        text = text.report || text.final_report || text.content || JSON.stringify(text);
    }

    if (typeof text === 'string') {
        // 检测是否为 JSON 字符串包装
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
                // 不是合法 JSON，可能是包含花括号的正常 Markdown，保持原样
            }
        }

        // 将 \n 转义序列还原为真正的换行
        text = text.replace(/\\n/g, '\n').replace(/\\t/g, '\t');
    }

    // 确保是字符串
    if (typeof text !== 'string') {
        text = String(text);
    }

    // ---- Markdown 渲染 ----
    let html = escapeHtml(text);

    // 标题
    html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>');
    html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>');
    html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>');

    // 粗体和斜体（注意：escapeHtml 后 ** 会被转义，需要先处理再 escape）
    // 重新实现：先处理 markdown，再 escape 其余部分
    html = renderMarkdown(text);

    els.reportContent.innerHTML = html;
}

/**
 * 简单 Markdown → HTML 渲染器
 * 支持：标题、粗体、列表、段落
 */
function renderMarkdown(md) {
    if (!md) return '';

    const lines = md.split('\n');
    let html = '';
    let inList = false;
    let listType = '';

    for (let i = 0; i < lines.length; i++) {
        let line = lines[i];

        // 空行 → 关闭列表
        if (!line.trim()) {
            if (inList) {
                html += listType === 'ul' ? '</ul>' : '</ol>';
                inList = false;
                listType = '';
            }
            continue;
        }

        // 标题
        let m = line.match(/^#### (.+)$/);
        if (m) { html += '<h4>' + processInline(m[1]) + '</h4>'; continue; }
        m = line.match(/^### (.+)$/);
        if (m) { html += '<h3>' + processInline(m[1]) + '</h3>'; continue; }
        m = line.match(/^## (.+)$/);
        if (m) { html += '<h2>' + processInline(m[1]) + '</h2>'; continue; }
        m = line.match(/^# (.+)$/);
        if (m) { html += '<h1>' + processInline(m[1]) + '</h1>'; continue; }

        // 无序列表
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

        // 有序列表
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

        // 引用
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

        // 分隔线
        if (line.match(/^[\-\*_]{3,}$/)) {
            if (inList) {
                html += listType === 'ul' ? '</ul>' : '</ol>';
                inList = false;
                listType = '';
            }
            html += '<hr>';
            continue;
        }

        // 普通段落
        if (inList) {
            html += listType === 'ul' ? '</ul>' : '</ol>';
            inList = false;
            listType = '';
        }
        html += '<p>' + processInline(line) + '</p>';
    }

    // 收尾：关闭未闭合的列表
    if (inList) {
        html += listType === 'ul' ? '</ul>' : '</ol>';
    }

    return html;
}

/**
 * 处理行内元素：粗体、斜体、代码
 */
function processInline(text) {
    // 先 escape HTML
    let result = escapeHtml(text);
    // 粗体
    result = result.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    // 斜体
    result = result.replace(/\*(.+?)\*/g, '<em>$1</em>');
    // 行内代码
    result = result.replace(/`([^`]+)`/g, '<code>$1</code>');
    return result;
}

// ============================================================
// 图表渲染 (Chart.js)
// ============================================================
function renderCharts(chartData, financialData) {
    // 销毁旧图表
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
}

function hideMessages() {
    els.errorMessage.style.display = 'none';
    els.infoMessage.style.display = 'none';
}

function resetResults() {
    els.resultsContainer.style.display = 'none';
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
// 示例数据加载（稳定演示文本）
// ============================================================
function loadSample() {
    els.textInput.value = SAMPLE_REPORT.trim();
    // 切换到文本 tab
    const textTab = document.querySelector('.tab-btn[data-tab="text"]');
    if (textTab) textTab.click();
    showInfo('示例年报已加载，点击"开始分析"即可体验');
}

const SAMPLE_REPORT = `
某某科技股份有限公司2024年年度报告显示，公司主营业务为智能制造设备、工业软件和数据服务。公司所属行业为智能制造与工业软件行业。2024年度公司实现营业收入12.80亿元，2023年度公司实现营业收入10.20亿元，营业收入同比增长25.49%。2024年度公司实现归属于母公司股东的净利润1.35亿元，2023年度公司实现归属于母公司股东的净利润0.95亿元，净利润同比增长42.11%。2024年末公司总资产为28.60亿元，总负债为11.20亿元，所有者权益为17.40亿元。2024年度公司实现毛利润4.10亿元，经营活动产生的现金流量净额为1.05亿元。

报告期内，公司持续加大工业智能化平台研发投入，新增多个智能制造项目订单。公司管理层方面，原财务负责人因个人原因离任，公司聘任新的财务负责人。公司在年报中提示，未来可能面临市场竞争加剧、客户集中度较高、原材料价格波动、研发投入回报周期较长、应收账款回款压力增加等风险。

公司董事会认为，2024年度公司整体经营情况良好，营业收入和净利润保持增长，但由于业务扩张速度较快，应收账款规模有所上升，后续需要关注现金流回款情况和负债水平变化。
`;
