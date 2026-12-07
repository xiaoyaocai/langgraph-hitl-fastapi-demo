# -*- coding: utf-8 -*-
"""生成《德国站新手卖家选品智能体-系统架构设计说明书》Word 文档。"""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


def set_run_font(run, size=11, bold=False, color=None, name="微软雅黑"):
    """统一设置中英文字体与字号。"""
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = name
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.get_or_add_rFonts()
    r_fonts.set(qn("w:eastAsia"), name)
    if color:
        run.font.color.rgb = color


def set_cell_shading(cell, fill):
    """设置表格单元格底色。"""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    shd.set(qn("w:val"), "clear")
    tc_pr.append(shd)


def build_document() -> Document:
    """组装完整架构说明书内容并返回 Document。"""
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.2)
        section.bottom_margin = Cm(2.2)
        section.left_margin = Cm(2.4)
        section.right_margin = Cm(2.4)

    def add_heading_cn(text, level=1):
        p = doc.add_heading(text, level=level)
        for run in p.runs:
            set_run_font(run, size={1: 18, 2: 14, 3: 12}.get(level, 11), bold=True)
        return p

    def add_para(text, size=11, bold=False, space_after=8):
        p = doc.add_paragraph()
        run = p.add_run(text)
        set_run_font(run, size=size, bold=bold)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.35
        return p

    def add_bullet(text, level=0):
        p = doc.add_paragraph(style="List Bullet")
        p.clear()
        run = p.add_run(text)
        set_run_font(run, size=11)
        p.paragraph_format.left_indent = Cm(0.5 + level * 0.5)
        p.paragraph_format.space_after = Pt(4)
        return p

    def add_code_block(text):
        p = doc.add_paragraph()
        run = p.add_run(text)
        set_run_font(run, size=9, name="Consolas")
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.left_indent = Cm(0.3)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "F5F5F5")
        shd.set(qn("w:val"), "clear")
        p._p.get_or_add_pPr().append(shd)
        return p

    def add_table(headers, rows, col_widths=None):
        table = doc.add_table(rows=1 + len(rows), cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(h)
            set_run_font(run, size=10, bold=True, color=RGBColor(255, 255, 255))
            set_cell_shading(cell, "1F4E79")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                cell = table.rows[r_idx + 1].cells[c_idx]
                cell.text = ""
                p = cell.paragraphs[0]
                run = p.add_run(str(val))
                set_run_font(run, size=9)
                if r_idx % 2 == 1:
                    set_cell_shading(cell, "F2F2F2")
        if col_widths:
            for row in table.rows:
                for i, w in enumerate(col_widths):
                    row.cells[i].width = Cm(w)
        doc.add_paragraph()
        return table

    # Cover
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(60)
    set_run_font(title.add_run("德国站新手卖家选品智能体"), size=26, bold=True, color=RGBColor(31, 78, 121))

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(sub.add_run("低成本 · 高利润 · 低风险"), size=16, bold=True, color=RGBColor(192, 80, 77))

    sub2 = doc.add_paragraph()
    sub2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(sub2.add_run("系统架构设计说明书"), size=18, bold=True)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.paragraph_format.space_before = Pt(40)
    set_run_font(
        meta.add_run(
            "版本：V1.0\n"
            "文档类型：详细架构设计\n"
            "适用场景：Amazon.de 新手卖家选品决策\n"
            "技术基座：LangGraph + FastAPI + Skill/Tool 分层\n"
            "日期：2026-03-01"
        ),
        size=11,
    )

    doc.add_page_break()

    add_heading_cn("目录", 1)
    for t in [
        "1. 文档目标与问题定义",
        "2. 总体架构总览",
        "3. 业务编排流水线（8 步）",
        "4. 智能体分层架构",
        "5. LangGraph 工作流设计",
        "6. Skill 能力层详细设计",
        "7. Tool / Data Integration 层",
        "8. 数据模型与状态设计",
        "9. 决策评分与选品排序算法",
        "10. HITL 人工审核节点",
        "11. 执行计划生成（7 天 / 30 天）",
        "12. 系统组件与部署架构",
        "13. 接口与事件设计",
        "14. 非功能需求与风控",
        "15. 分期落地路线图",
        "16. 附录：示例输出结构",
    ]:
        add_para(t, space_after=4)

    doc.add_page_break()

    # 1
    add_heading_cn("1. 文档目标与问题定义", 1)
    add_heading_cn("1.1 用户问题", 2)
    add_para("典型用户提问：")
    add_para("「我是新手卖家，请分析现在哪个品在德国好卖？需要满足低成本、高利润、风险低。」", bold=True)

    add_heading_cn("1.2 系统目标", 2)
    add_para(
        "构建一个可编排、可调用数据工具、可解释决策的选品智能体，自动完成从市场调研到执行计划的端到端分析，"
        "并输出可落地的德国站（Amazon.de）选品建议。"
    )

    add_heading_cn("1.3 约束与成功标准", 2)
    add_table(
        ["维度", "约束定义", "成功标准"],
        [
            ["低成本", "1688 采购成本可控、轻小件优先、试单量小", "建议品单件采购成本落在新手预算区间，可解释"],
            ["高利润", "售价 - 佣金 - FBA - 广告 - 物流 - 退货预留 > 目标净利率", "净利率与 ROI 可量化，并给出敏感度分析"],
            ["低风险", "认证/专利/退货/季节性可控", "风险等级与阻断项明确，无致命红线"],
            ["可执行", "输出 7 天 / 30 天行动建议", "卖家可按清单行动，不依赖额外专家解读"],
            ["可审计", "每一步数据来源可追溯", "数据缺口显式标记，避免幻觉决策"],
        ],
        [2.5, 7, 7],
    )

    # 2
    add_heading_cn("2. 总体架构总览", 1)
    add_heading_cn("2.1 分层模型", 2)
    add_para(
        "系统采用「编排层 → 分析决策层 → Skill 能力层 → Tool/Data 集成层 → 数据源层」五层架构，"
        "上层只消费下层契约，避免 Agent 直接耦合外部 API。"
    )
    add_code_block(
        "┌────────────────────────────────────────────────────────────┐\n"
        "│  Interaction Layer（交互层）                                 │\n"
        "│  Web / Chat / API  ·  HITL 审核面板  ·  报告导出 Word/PDF    │\n"
        "└────────────────────────────┬───────────────────────────────┘\n"
        "                             │\n"
        "┌────────────────────────────▼───────────────────────────────┐\n"
        "│  Orchestration Layer（编排层 · LangGraph）                   │\n"
        "│  Planner · Router · Checkpoint · HITL Interrupt · Memory   │\n"
        "└────────────────────────────┬───────────────────────────────┘\n"
        "                             │\n"
        "┌────────────────────────────▼───────────────────────────────┐\n"
        "│  Analyst Layer（分析与决策层）                               │\n"
        "│  多维比较 · 机会识别 · 利润测算 · 缺口标记 · 排序决策        │\n"
        "└────────────────────────────┬───────────────────────────────┘\n"
        "                             │\n"
        "┌────────────────────────────▼───────────────────────────────┐\n"
        "│  Skill Layer（能力层）                                       │\n"
        "│  市场研究 / 关键词 / 竞品 / 利润 / Listing / 图片视频        │\n"
        "└────────────────────────────┬───────────────────────────────┘\n"
        "                             │\n"
        "┌────────────────────────────▼───────────────────────────────┐\n"
        "│  Tool / Data Integration Layer                              │\n"
        "│  Amazon API · 卖家精灵/SIF · 1688 · ERP · 浏览器自动化      │\n"
        "└────────────────────────────┬───────────────────────────────┘\n"
        "                             │\n"
        "┌────────────────────────────▼───────────────────────────────┐\n"
        "│  Data Sources（数据源）                                      │\n"
        "│  搜索量/趋势 · 竞品评论 · 费用表 · 供应链报价 · 认证库       │\n"
        "└────────────────────────────────────────────────────────────┘"
    )

    add_heading_cn("2.2 核心设计原则", 2)
    for t in [
        "契约驱动：Skill 对外暴露稳定输入输出 Schema，内部可替换数据供应商。",
        "数据优先于观点：Analyst 只能基于 Tool 返回的结构化事实做推理；缺口必须标记。",
        "目标函数显式化：低成本 / 高利润 / 低风险写成可计算分数，而非模糊形容词。",
        "Human-in-the-Loop：关键节点（定品、上架预算、认证决策）可暂停人工确认。",
        "可回放：LangGraph Checkpoint + 工具调用日志，支持复盘「为何选这个品」。",
    ]:
        add_bullet(t)

    # 3
    add_heading_cn("3. 业务编排流水线（8 步）", 1)
    add_para("用户一次提问触发完整流水线。每一步对应一个 LangGraph 子图或节点簇，产物写入共享 State，供后续步骤消费。")
    add_table(
        ["步骤", "核心任务", "主力能力", "输出产物"],
        [
            ["S1 市场需求调研", "搜索量、趋势、季节性", "MarketResearchSkill", "MarketSnapshot[]"],
            ["S2 候选品发现", "潜在商品与关键词", "KeywordSkill + Discovery", "CandidateProduct[]"],
            ["S3 竞争分析", "头部集中度、评论门槛、流量结构", "CompetitorSkill", "CompetitionReport"],
            ["S4 供应链分析", "1688 成本、重量、包装", "SupplyChainTool", "SupplyQuote[]"],
            ["S5 利润测算", "售价、佣金、FBA、广告、物流", "ProfitSkill", "ProfitSheet"],
            ["S6 风险评估", "认证、专利、退货、季节性", "RiskAnalyst", "RiskProfile"],
            ["S7 选品排序", "综合三目标筛选优先级", "Ranker", "RankedList"],
            ["S8 执行计划", "7 天 / 30 天行动建议", "Planner + ListingSkill", "ActionPlan"],
        ],
        [3.5, 5.5, 4, 3.5],
    )

    add_heading_cn("3.1 步骤依赖关系", 2)
    add_code_block(
        "S1 市场调研 ──► S2 候选发现 ──► S3 竞争分析 ──┐\n"
        "                                    │\n"
        "                 ┌──────────────────┘\n"
        "                 ▼\n"
        "              S4 供应链 ──► S5 利润测算 ──► S6 风险 ──► S7 排序 ──► S8 计划\n"
        "                 ▲                              │\n"
        "                 └──────── 数据不足回退补采 ◄────┘"
    )

    add_heading_cn("3.2 各步骤输入输出契约（摘要）", 2)

    add_heading_cn("S1 市场需求调研", 3)
    add_bullet("输入：目标站点=DE、卖家画像（新手）、预算上限、类目偏好（可空）")
    add_bullet("过程：拉取类目/关键词搜索量、近 12–24 月趋势、季节指数、需求稳定性")
    add_bullet("输出：MarketSnapshot{keyword, search_volume, trend_score, seasonality, confidence, source}")
    add_bullet("缺口规则：无权威搜索量时标记 data_gap=true，禁止直接宣称「爆品」")

    add_heading_cn("S2 候选品发现", 3)
    add_bullet("输入：S1 高潜力关键词池 + 过滤条件（轻小件、非高危类目）")
    add_bullet("过程：扩展长尾词、挖掘潜在 ASIN/产品簇、去重与类目归一")
    add_bullet("输出：CandidateProduct{product_cluster, seed_keywords, approx_price_band, why_candidate}")

    add_heading_cn("S3 竞争分析", 3)
    add_bullet("输入：候选品列表")
    add_bullet("过程：计算头部卖家集中度（CR3/CR5）、评论门槛、新品存活率、广告依赖度、Review 增速")
    add_bullet("输出：CompetitionReport{concentration, review_barrier, traffic_mix, opportunity_score}")

    add_heading_cn("S4 供应链分析", 3)
    add_bullet("输入：候选品规格关键词（材质、尺寸、件数）")
    add_bullet("过程：1688 询价/相似货源匹配，评估起订量、重量体积、包装、交期")
    add_bullet("输出：SupplyQuote{unit_cost, moq, weight_g, package, lead_days, supplier_tier}")

    add_heading_cn("S5 利润测算", 3)
    add_bullet("输入：建议售价区间 + 供应链成本 + Amazon.de 费用模型")
    add_bullet("过程：佣金、FBA、仓储、广告 ACOS 假设、退货率预留、头程分摊")
    add_bullet("输出：ProfitSheet{asp, cogs, fees, ad_cost, net_profit, margin, breakeven_acos}")

    add_heading_cn("S6 风险评估", 3)
    add_bullet("输入：品类属性 + 竞品合规线索 + 季节性")
    add_bullet("过程：CE/GPSR、专利外观、品牌侵权、退货敏感、强季节性、政策变动")
    add_bullet("输出：RiskProfile{level, blockers[], warnings[], mitigations[]}")

    add_heading_cn("S7 选品排序", 3)
    add_bullet("输入：利润、竞争机会、风险、成本可控性分数")
    add_bullet("过程：多目标加权 + 硬约束过滤（有阻断风险直接淘汰）")
    add_bullet("输出：RankedList（TopN + 每项得分拆解与否决原因）")

    add_heading_cn("S8 执行计划", 3)
    add_bullet("输入：Top1–Top3 选品结果")
    add_bullet("过程：拆解采样、测款、Listing、广告、补货节奏；生成 7/30 天清单")
    add_bullet("输出：ActionPlan{day7[], day30[], budget_estimate, kpi_checkpoints}")

    # 4
    add_heading_cn("4. 智能体分层架构", 1)
    add_heading_cn("4.1 Interaction / 交互层", 2)
    add_bullet("Chat 入口：自然语言提问 → 解析卖家约束（预算、是否有品牌、能否做认证）")
    add_bullet("进度可视化：展示当前处于 S1–S8 哪一步、已调用哪些工具、数据置信度")
    add_bullet("HITL 面板：人工确认 Top 候选、调整权重（更看重利润还是更避险）")
    add_bullet("报告导出：结构化选品报告（Word/Markdown）")

    add_heading_cn("4.2 Orchestration / 编排层", 2)
    add_para("推荐基于 LangGraph StateGraph 实现，理由：多步骤有状态、可并行工具调用、可中断恢复，与本仓库 HITL Demo 一致。")
    add_bullet("Planner：将用户目标编译为执行计划（哪些 Skill、并行/串行）")
    add_bullet("Router：按数据完整度决定「继续 / 补采 / 人工介入」")
    add_bullet("Checkpoint：每步落盘，支持失败重试与会话续跑")
    add_bullet("Memory：记住卖家偏好（只做轻小件、不做带电、预算 ≤ X）")

    add_heading_cn("4.3 Analyst / 分析与决策层", 2)
    add_para("Analyst 不做原始爬取，只消费 Skill 结构化结果，职责包括：")
    for t in [
        "多维数据比较：需求、竞争、成本、利润、风险同屏对齐",
        "识别需求增长与竞争机会：高搜索 + 低集中度 + 可穿越评论门槛",
        "计算成本与净利润：统一德国站费用假设与情景分析（乐观/基准/悲观）",
        "对数据缺口标记：missing_fields、low_confidence_sources、需要人工核验项",
    ]:
        add_bullet(t)

    add_heading_cn("4.4 Skill 能力层（业务能力封装）", 2)
    add_para("Skill = 面向业务的能力单元，内部可调用多个 Tool。Skill 对 Agent 暴露语义化接口，而不是暴露「某个第三方 API 字段」。")

    add_heading_cn("4.5 Tool / Data Integration 层", 2)
    add_para("负责鉴权、限流、缓存、字段映射、失败降级。同一业务指标可配置主备数据源（例如搜索量：卖家精灵主、SIF 备）。")

    # 5
    add_heading_cn("5. LangGraph 工作流设计", 1)
    add_heading_cn("5.1 推荐图结构", 2)
    add_code_block(
        "START\n"
        "  → parse_intent                 # 解析站点/约束/目标权重\n"
        "  → market_research              # S1 Skill\n"
        "  → discover_candidates          # S2（可并行扩展词）\n"
        "  → competition_analysis         # S3（候选并行 fan-out）\n"
        "  → supply_chain_analysis        # S4\n"
        "  → profit_calculation           # S5\n"
        "  → risk_assessment              # S6\n"
        "  → rank_products                # S7\n"
        "  → hitl_review (interrupt)      # 人工确认 TopN / 调权重\n"
        "  → build_action_plan            # S8\n"
        "  → render_report\n"
        "  → END\n"
        "\n"
        "旁路：\n"
        "  any_step → data_gap_router → tool_backfill → resume_step\n"
        "  risk.blocker → reject_and_rerank"
    )

    add_heading_cn("5.2 并行策略", 2)
    add_bullet("S3 竞争分析：按候选品 fan-out 并行调用竞品 Tool，再汇总")
    add_bullet("S4 与部分风险预检可部分并行（认证类目规则可先跑）")
    add_bullet("工具调用超时：单源失败切换备用源，不阻断整图（降级 + gap 标记）")

    add_heading_cn("5.3 与本仓库技术映射", 2)
    add_table(
        ["现有能力", "选品智能体用法"],
        [
            ["LangGraph + Checkpoint", "S1–S8 状态机与断点续跑"],
            ["HITL interrupt/resume", "定品确认、预算确认、认证决策"],
            ["FastAPI SSE 流式", "向前端推送步骤进度与中间结论"],
            ["Mongo 短期记忆", "会话线程状态、工具结果缓存键"],
            ["长期记忆 / RAG", "沉淀卖家偏好、合规知识、历史选品复盘"],
            ["MCP / Tool Calling", "对接 Amazon/1688/卖家精灵等外部工具"],
        ],
        [5, 11],
    )

    # 6
    add_heading_cn("6. Skill 能力层详细设计", 1)
    add_table(
        ["Skill", "职责", "依赖 Tool", "输出"],
        [
            ["市场研究 Skill", "输入站点与类目，输出搜索量/趋势/季节性快照", "Amazon 数据 API、卖家精灵/SIF", "MarketSnapshot[]"],
            ["关键词分析 Skill", "种子词扩展、相关性、转化意图分层", "关键词及搜索量工具", "KeywordUniverse"],
            ["竞品分析 Skill", "头部集中度、评论门槛、流量结构", "竞争商品数据", "CompetitionReport"],
            ["利润计算 Skill", "售价情景下的净利与敏感度", "Amazon 费用数据 + 供应链价格", "ProfitSheet"],
            ["Listing Skill", "标题/五点/A+ 大纲与关键词埋词建议", "关键词结果 + 竞品文案特征", "ListingDraft"],
            ["图片视频 Skill", "主图/场景图/短视频脚本与拍摄清单", "竞品视觉特征 + 卖点", "CreativeBrief"],
        ],
        [3.2, 5.5, 4.5, 3],
    )

    add_heading_cn("6.1 Skill 统一接口规范", 2)
    add_code_block(
        "SkillRequest {\n"
        '  skill_name: str\n'
        "  goal: str\n"
        '  locale: "de-DE"\n'
        '  marketplace: "amazon.de"\n'
        "  constraints: { budget, risk_appetite, product_constraints }\n"
        "  context: { upstream_artifacts }\n"
        "}\n"
        "\n"
        "SkillResponse {\n"
        "  ok: bool\n"
        "  data: object                 # 结构化业务结果\n"
        "  evidence: Evidence[]         # 来源、时间戳、原始字段引用\n"
        "  gaps: DataGap[]              # 缺失指标与影响说明\n"
        "  confidence: 0~1\n"
        "  next_actions?: string[]      # 建议补采或人工核验\n"
        "}"
    )

    add_heading_cn("6.2 Skill 内部实现模式", 2)
    add_bullet("Retrieve：调用 Tool 拿原始数据，带缓存 TTL（趋势类 24h，费用表 7d）")
    add_bullet("Normalize：统一货币 EUR、重量 g、类目树、时间窗")
    add_bullet("Score：生成中间分数（demand_score / competition_score 等）")
    add_bullet("Explain：产出中文可读解释，供报告与 HITL 展示")

    # 7
    add_heading_cn("7. Tool / Data Integration 层", 1)
    add_para(
        "实际页面记录中可能只看到「调用了 1 个工具」，但内部应是门面（Facade）聚合多个数据源。"
        "对外一个 tool，对内多 provider。"
    )

    add_heading_cn("7.1 推荐工具清单", 2)
    add_table(
        ["工具名", "能力", "典型实现", "治理要求"],
        [
            ["跨境电商市场数据", "类目规模、趋势、季节性", "卖家精灵 / SIF / Keepa 等", "主备切换"],
            ["关键词及搜索量", "月搜、相关词、ABA 排名", "关键词工具 API", "强制带时间窗"],
            ["竞争商品数据", "BSR、评论数、卖家数、广告痕迹", "竞品分析 API / 爬虫网关", "合规限流"],
            ["供应链价格", "1688 单价、MOQ、重量", "1688 开放能力 / 浏览器自动化", "人工复核抽样"],
            ["Amazon 费用数据", "佣金、FBA、低价商城规则", "官方费用表 + 计算器", "版本化管理"],
            ["合规与认证库", "CE/GPSR/包装法/WEEE", "内部知识库 / RAG", "高风险硬拦截"],
            ["ERP / 浏览器自动化", "补齐无 API 页面字段", "Playwright 网关", "仅只读采集"],
        ],
        [3.2, 4, 4.5, 3.5],
    )

    add_heading_cn("7.2 门面工具设计（对 Agent 可见）", 2)
    add_para("为降低 Agent 工具选择复杂度，建议对 LLM 只暴露 1 个高层工具，例如：")
    add_code_block(
        "tool: germany_product_research\n"
        "args:\n"
        "  phase: market | keyword | competition | supply | fees | all\n"
        '  query: "德国新手低成本高利润低风险选品"\n'
        "  constraints: {...}\n"
        "returns:\n"
        "  bundled_dataset + gaps + sources"
    )
    add_para("Analyst / Skill 再按 phase 拆分内部调用。这样「页面只显示调用了 1 个工具」，但架构上仍保持多源集成。")

    add_heading_cn("7.3 集成适配器模式", 2)
    add_code_block(
        "AmazonDataAdapter        → search_volume / fees / catalog\n"
        "SellerSpiritOrSifAdapter  → trend / competition / keyword\n"
        "Supply1688Adapter         → quote / weight / packaging\n"
        "BrowserAutomationAdapter  → fallback scrape (read-only)\n"
        "ErpAdapter                → historical purchase & fulfillment cost\n"
        "ComplianceKnowledgeAdapter→ certification & patent checklist"
    )

    add_heading_cn("7.4 缓存、限流与降级", 2)
    add_bullet("缓存键：marketplace + metric + entity_id + time_bucket")
    add_bullet("限流：按供应商 QPS；超限排队或返回 stale+flag")
    add_bullet("降级：主源失败 → 备源 → 历史缓存 → gap 标记并继续可计算部分")
    add_bullet("审计：每次 ToolCall 记录 request_id、latency、provider、row_count")

    # 8
    add_heading_cn("8. 数据模型与状态设计", 1)
    add_heading_cn("8.1 LangGraph State（核心字段）", 2)
    add_code_block(
        "ProductSelectionState {\n"
        '  user_profile: { experience: "newbie", budget_eur, max_risk: "low" }\n'
        "  objectives: { low_cost: w1, high_margin: w2, low_risk: w3 }  # 权重和为 1\n"
        "  market_snapshots: MarketSnapshot[]\n"
        "  candidates: CandidateProduct[]\n"
        "  competition: dict[candidate_id, CompetitionReport]\n"
        "  supply: dict[candidate_id, SupplyQuote]\n"
        "  profits: dict[candidate_id, ProfitSheet]\n"
        "  risks: dict[candidate_id, RiskProfile]\n"
        "  ranking: RankedItem[]\n"
        "  action_plan: ActionPlan | null\n"
        "  gaps: DataGap[]\n"
        "  human_feedback: { approved_ids[], weight_overrides, comments } | null\n"
        "  report_markdown / report_docx_path\n"
        "}"
    )

    add_heading_cn("8.2 关键实体字段建议", 2)
    add_table(
        ["实体", "关键字段"],
        [
            ["MarketSnapshot", "keyword, volume, yoy_growth, seasonality_index, months_peak[], confidence"],
            ["CandidateProduct", "cluster_id, title_proto, category, price_band, keywords[], reasons[]"],
            ["CompetitionReport", "cr3, median_reviews, new_entrants_90d, ad_intensity, opportunity_score"],
            ["SupplyQuote", "unit_cost_cny/eur, moq, weight_g, dims, packaging_cost, lead_days"],
            ["ProfitSheet", "asp, referral_fee, fba_fee, inbound, ads, return_reserve, net_margin"],
            ["RiskProfile", "level(low/mid/high), blockers, warnings, cert_needed[], patent_flags"],
            ["RankedItem", "candidate_id, total_score, score_breakdown, veto_reason?"],
            ["ActionPlan", "day7_tasks[], day30_tasks[], budget, kpis[]"],
        ],
        [4, 12],
    )

    # 9
    add_heading_cn("9. 决策评分与选品排序算法", 1)
    add_heading_cn("9.1 硬约束（一票否决）", 2)
    for t in [
        "存在明确专利/品牌侵权高风险",
        "德国强制认证短期无法完成且成本超出预算",
        "重量/尺寸导致物流后净利率恒为负",
        "强季节品且已过备货窗口（对新手默认规避）",
        "数据严重缺失导致利润无法估算（进入补采或人工，不进入 Top 推荐）",
    ]:
        add_bullet(t)

    add_heading_cn("9.2 软评分（示例权重，可 HITL 调整）", 2)
    add_table(
        ["目标", "默认权重", "组成指标（示例）"],
        [
            ["低成本", "0.30", "采购成本分位、轻小件系数、MOQ 友好度、试错成本"],
            ["高利润", "0.40", "净利率、盈亏平衡 ACOS、价格带宽、费用稳定性"],
            ["低风险", "0.30", "认证复杂度反分、退货预期、季节波动、竞争报复风险"],
        ],
        [3, 3, 10],
    )
    add_para("总分 = Σ(权重 × 归一化子分)。输出必须附带 score_breakdown，避免黑盒。")

    add_heading_cn("9.3 利润测算公式（基准情景）", 2)
    add_code_block(
        "净利 = 售价\n"
        "      - 采购成本（含包装）\n"
        "      - 头程摊销\n"
        "      - Amazon 佣金\n"
        "      - FBA 履约费\n"
        "      - 广告花费（售价 × 假设 ACOS）\n"
        "      - 退货预留\n"
        "      - 其他（仓储、汇损、平台活动费用预留）\n"
        "\n"
        "净利率 = 净利 / 售价\n"
        "ROI ≈ 净利 / （采购 + 头程 + 初期广告测试预算）"
    )
    add_para("必须同时输出乐观 / 基准 / 悲观三套假设（主要扰动：ACOS、退货率、售价下滑）。")

    # 10
    add_heading_cn("10. HITL 人工审核节点", 1)
    add_para("新手场景下，自动化不能替代最终责任，建议在以下节点 interrupt：")
    add_table(
        ["节点", "人工做什么", "不通过时系统行为"],
        [
            ["候选确认", "从 Top5 勾选继续深挖的品", "按新集合重跑 S4–S7"],
            ["权重调整", "更偏利润或更偏避险", "按新权重重排"],
            ["合规确认", "确认能否做 CE/包装法注册", "有 blocker 的品淘汰"],
            ["预算确认", "确认 7/30 天投入上限", "收缩采样数量与广告预算建议"],
            ["最终定品", "批准执行计划", "生成正式报告并归档"],
        ],
        [3, 6, 7],
    )

    # 11
    add_heading_cn("11. 执行计划生成（7 天 / 30 天）", 1)
    add_heading_cn("11.1 7 天行动建议（验证期）", 2)
    for t in [
        "Day1：锁定 Top1 品与关键词清单；确认禁售/认证初筛",
        "Day2：1688 找 3 家货源询价，对比重量包装；下小样",
        "Day3：完成利润表（三情景）与 FBA 尺寸分段确认",
        "Day4：竞品 Listing/评价痛点拆解；起草中文卖点再译德/英",
        "Day5：主图草图与拍摄清单；商标/外观风险再核",
        "Day6：账号与欧洲合规路径确认（GPSR 责任人等）",
        "Day7：决定 Go / No-Go；若 Go，下达首批试销采购",
    ]:
        add_bullet(t)

    add_heading_cn("11.2 30 天行动建议（测款期）", 2)
    for t in [
        "Week1：到货质检、包装优化、测重量体积、完善合规标签",
        "Week2：上架 Listing + A+ 基础版；开启自动广告小预算",
        "Week3：看搜索词报告，淘汰低效词；优化主图点击率",
        "Week4：评估 TOC（出单、ACOS、退货、评论）；决定加库存或止损换品",
    ]:
        add_bullet(t)
    add_para("计划中每项任务需绑定：负责人角色、预估费用、成功指标（KPI）、失败退出条件。")

    # 12
    add_heading_cn("12. 系统组件与部署架构", 1)
    add_heading_cn("12.1 逻辑组件", 2)
    add_table(
        ["组件", "技术建议", "职责"],
        [
            ["api-gateway", "FastAPI", "会话创建、鉴权、SSE 推送"],
            ["agent-orchestrator", "LangGraph Worker", "执行 S1–S8 图"],
            ["skill-runtime", "Python services", "Skill 执行与 Schema 校验"],
            ["tool-gateway", "Adapter Hub", "外部 API/自动化统一出口"],
            ["state-store", "MongoDB", "checkpoint、短记忆、工具缓存"],
            ["vector-store", "Qdrant", "合规知识、历史报告 RAG"],
            ["report-service", "python-docx 等", "生成选品报告"],
            ["frontend", "React", "对话、进度、HITL、报告下载"],
        ],
        [4, 4, 8],
    )

    add_heading_cn("12.2 部署拓扑（简图）", 2)
    add_code_block(
        "Browser/Chat UI\n"
        "      │ HTTPS / SSE\n"
        "FastAPI Gateway ──► LangGraph Orchestrator\n"
        "                        │\n"
        "            ┌───────────┼───────────┐\n"
        "            ▼           ▼           ▼\n"
        "       Skill Runtime  Tool Gateway  Report Service\n"
        "            │           │\n"
        "            │     ┌─────┼──────┬────────┐\n"
        "            │     ▼     ▼      ▼        ▼\n"
        "            │  Amazon  精灵  1688/ERP  Browser\n"
        "            ▼\n"
        "        MongoDB + Qdrant"
    )

    # 13
    add_heading_cn("13. 接口与事件设计", 1)
    add_heading_cn("13.1 主要 API", 2)
    add_table(
        ["API", "方法", "说明"],
        [
            ["/selection/start", "POST", "创建选品任务：站点、约束、目标权重"],
            ["/selection/{id}/stream", "GET SSE", "流式推送步骤事件与中间结论"],
            ["/selection/{id}/resume", "POST", "HITL 反馈后继续"],
            ["/selection/{id}/report", "GET", "下载 Word/Markdown 报告"],
            ["/selection/{id}/state", "GET", "查看完整状态与 gaps"],
        ],
        [5, 2.5, 8.5],
    )

    add_heading_cn("13.2 SSE 事件类型", 2)
    for t in [
        "step.started / step.finished",
        "tool.called / tool.result_summary（不暴露敏感原始密钥字段）",
        "gap.found",
        "ranking.updated",
        "hitl.required",
        "report.ready",
        "error.recoverable / error.fatal",
    ]:
        add_bullet(t)

    # 14
    add_heading_cn("14. 非功能需求与风控", 1)
    add_heading_cn("14.1 质量属性", 2)
    add_table(
        ["属性", "要求"],
        [
            ["准确性", "涉及数字的结论必须可追溯到 Tool evidence；禁止无来源编造销量"],
            ["时效性", "趋势/竞争数据标注采集时间；过期自动刷新"],
            ["可用性", "单数据源故障不导致整体不可用"],
            ["安全性", "API Key 仅存在于 Tool Gateway；前端不可见"],
            ["合规性", "采集遵守站点条款；自动化以只读为主"],
            ["可解释性", "推荐理由、否决原因、权重贡献必须可见"],
        ],
        [3, 13],
    )

    add_heading_cn("14.2 反幻觉策略", 2)
    for t in [
        "Analyst Prompt 强制：只能引用 state 内 evidence；否则输出「数据不足」",
        "数值字段由代码计算（利润公式），LLM 只负责解释与计划文案",
        "报告生成前跑 Schema 校验与一致性校验（售价变动则利润必须重算）",
    ]:
        add_bullet(t)

    # 15
    add_heading_cn("15. 分期落地路线图", 1)
    add_table(
        ["阶段", "范围", "交付"],
        [
            ["MVP（2–3 周）", "S1–S7 主路径 + 手工/半自动数据接入 + 报告", "可对「德国新手选品」跑通一轮并输出 Top3"],
            ["V1（4–6 周）", "完整 Tool Gateway、利润引擎、HITL、7/30 天计划", "产品化 API + 前端进度与审核"],
            ["V2", "Listing/图片视频 Skill、ERP 联动、自动补采", "从选品到上架素材半自动"],
            ["V3", "多站点（UK/FR/IT）、持续监控与复盘 Agent", "选品后运营闭环"],
        ],
        [3, 7, 6],
    )

    add_heading_cn("15.1 MVP 最小闭环建议", 2)
    add_para(
        "即使外部 API 未齐备，也可先用「门面工具 + 模拟/半自动录入」打通编排与决策层，"
        "优先验证：目标权重、否决规则、报告结构是否对新手有用。"
        "数据源可逐个替换为真实 Provider，无需改动上层 Graph。"
    )

    # 16
    add_heading_cn("16. 附录：示例输出结构", 1)
    add_heading_cn("16.1 最终报告目录建议", 2)
    for t in [
        "一、结论摘要（Top3 与推荐理由一句话）",
        "二、目标与约束（低成本/高利润/低风险权重）",
        "三、市场机会（搜索量、趋势、季节性）",
        "四、候选与竞争对比表",
        "五、供应链与利润情景表",
        "六、风险清单与阻断项",
        "七、综合排序与得分拆解",
        "八、7 天 / 30 天执行计划",
        "九、数据来源与缺口声明",
    ]:
        add_bullet(t)

    add_heading_cn("16.2 结论摘要示例（格式）", 2)
    add_code_block(
        "推荐优先：【商品簇 A】\n"
        "- 匹配：低成本✓ 高利润✓（基准净利率 x%） 低风险✓\n"
        "- 关键证据：月搜量… / CR3=… / 评论门槛… / 预估采购… / FBA…\n"
        "- 主要风险：…（可缓解：…）\n"
        "- 数据缺口：…（建议人工核验：…）\n"
        "- 下一步：执行 7 天验证清单，预算约 €…"
    )

    add_heading_cn("16.3 架构落地检查清单", 2)
    for t in [
        "是否已将 8 步映射为 Graph 节点/子图？",
        "是否对 LLM 只暴露稳定 Facade Tool，内部多 Provider？",
        "利润是否由代码引擎计算而非模型口算？",
        "风险阻断是否在排序前硬过滤？",
        "HITL 是否覆盖定品与合规？",
        "报告是否强制附带 evidence 与 gaps？",
        "缓存/限流/降级是否在 Tool Gateway 统一处理？",
    ]:
        add_bullet(t)

    doc.add_paragraph()
    end = doc.add_paragraph()
    end.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(end.add_run("— 文档结束 —"), size=11, color=RGBColor(127, 127, 127))
    return doc


def main():
    """写出 Word 到 docs 目录。"""
    out = Path(__file__).resolve().parent / "德国站新手卖家选品智能体-系统架构设计说明书.docx"
    doc = build_document()
    doc.save(out)
    print(out)
    print("bytes", out.stat().st_size)


if __name__ == "__main__":
    main()
