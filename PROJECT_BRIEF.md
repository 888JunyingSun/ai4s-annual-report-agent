\# AI4S 课程大作业项目说明



\## 项目名称



基于阿里云通义千问的上市公司年报关键信息抽取与财务风险分析智能体



\## 项目目标



开发一个专业智能体应用。用户可以粘贴上市公司年报文本，或上传年报 PDF/图片截图。系统调用阿里云百炼通义千问模型，对年报进行关键信息抽取、财务指标计算、风险分析，并生成结构化分析报告。



\## 技术要求



1\. 后端使用 FastAPI。

2\. 前端使用简单 HTML/CSS/JavaScript，不使用复杂框架。

3\. 大模型调用使用 OpenAI Python SDK 兼容阿里云百炼接口。

4\. API Key 从环境变量读取，不允许写死在代码中。

5\. 文本模型使用 qwen-plus。

6\. 视觉模型预留 qwen3-vl-plus。

7\. 支持用户粘贴文本。

8\. 支持 PDF 文件上传，优先用 PyMuPDF 提取文字。

9\. 支持图片上传，调用 qwen3-vl-plus 做文字识别与表格理解。

10\. 系统要有“Agent 工作流记录”，在页面展示每一步执行过程。

11\. 系统要有财务指标计算工具，不能完全依赖大模型计算。

12\. 系统要有一个简单财务知识库文件 finance\_kb.md。

13\. 系统输出包括：

&#x20;   - 公司基本信息

&#x20;   - 核心财务数据

&#x20;   - 财务指标计算

&#x20;   - 风险等级

&#x20;   - 风险原因

&#x20;   - 结构化分析报告

&#x20;   - 可视化图表数据



\## 项目结构要求



ai4s-annual-report-agent/

&#x20; backend/

&#x20;   app/

&#x20;     main.py

&#x20;     config.py

&#x20;     qwen\_client.py

&#x20;     prompts.py

&#x20;     finance\_tools.py

&#x20;     parser.py

&#x20;     report\_service.py

&#x20;   data/

&#x20;     finance\_kb.md

&#x20;   requirements.txt

&#x20; frontend/

&#x20;   index.html

&#x20;   style.css

&#x20;   app.js

&#x20; README.md

&#x20; .gitignore



\## 页面要求



页面包含：



1\. 项目标题

2\. 年报文本输入框

3\. PDF/图片上传区域

4\. 开始分析按钮

5\. Agent 工作流进度展示

6\. 公司信息表格

7\. 财务指标表格

8\. 风险分析卡片

9\. 最终报告区域

10\. 图表区域，可以使用 Chart.js



\## 后端接口



GET /

返回前端页面。



POST /api/analyze-text

输入年报文本，返回分析结果。



POST /api/analyze-file

上传 PDF 或图片，返回分析结果。



GET /api/health

健康检查。



\## 注意事项



1\. 请写出可运行代码。

2\. 请保证异常处理完整。

3\. 请保证返回 JSON 结构稳定。

4\. 请在 README 中写清楚如何运行、如何配置阿里云 API Key、如何部署。

5\. 不要把 API Key 写死在代码中。

6\. 不要把 .env 文件提交到 GitHub。

