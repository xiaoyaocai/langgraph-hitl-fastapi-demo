import { useMemo, useState } from "react";
import { resumeSelection, startSelection } from "./api/selectionApi";
import HitlPanel from "./components/HitlPanel.jsx";
import PipelineSteps from "./components/PipelineSteps.jsx";
import RankingTable from "./components/RankingTable.jsx";
import ReportPanel from "./components/ReportPanel.jsx";

const DEFAULT_QUERY = "我是新手卖家，请分析现在哪个品在德国好卖？需要满足低成本，高利润，风险低";

export default function App() {
  const [query, setQuery] = useState(DEFAULT_QUERY);
  const [budget, setBudget] = useState(1500);
  const [maxCost, setMaxCost] = useState(40);
  const [lowCost, setLowCost] = useState(0.3);
  const [highMargin, setHighMargin] = useState(0.4);
  const [lowRisk, setLowRisk] = useState(0.3);
  const [useLive, setUseLive] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [state, setState] = useState(null);
  const [selectedIds, setSelectedIds] = useState(new Set());
  const [comments, setComments] = useState("");

  const statusLabel = useMemo(() => {
    if (!state) return "待启动";
    if (state.status === "awaiting_human") return "等待人工确认";
    if (state.status === "completed") return "已完成";
    if (state.status === "failed") return "失败";
    if (state.status === "running") return "运行中";
    return state.status;
  }, [state]);

  const onStart = async () => {
    setBusy(true);
    setError("");
    setState(null);
    setSelectedIds(new Set());
    setComments("");
    try {
      const result = await startSelection({
        query,
        use_live_data: useLive,
        profile: {
          experience: "newbie",
          budget_eur: Number(budget),
          max_unit_cost_cny: Number(maxCost),
          prefer_lightweight: true,
          avoid_electronics: true,
          marketplace: "DE",
          locale: "de-DE",
        },
        objectives: {
          low_cost: Number(lowCost),
          high_margin: Number(highMargin),
          low_risk: Number(lowRisk),
        },
      });
      setState(result);
      const auto = new Set((result.ranking || []).filter((r) => !r.veto_reason).slice(0, 2).map((r) => r.candidate_id));
      setSelectedIds(auto);
    } catch (err) {
      setError(err.message || String(err));
    } finally {
      setBusy(false);
    }
  };

  const onApprove = async () => {
    if (!state?.task_id) return;
    setBusy(true);
    setError("");
    try {
      const result = await resumeSelection(state.task_id, {
        action: "approve",
        approved_ids: Array.from(selectedIds),
        comments,
      });
      setState(result);
    } catch (err) {
      setError(err.message || String(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="app-shell">
      <header className="hero">
        <h1 className="brand">德国站选品智能体</h1>
        <p>
          面向新手卖家的分层 Agent：市场调研 → 候选发现 → 竞争/供应链/利润/风险 → 排序 → HITL → 7/30 天执行计划。
          数据层对接稳卖 Wenmai Skills（卖家精灵 / SIF / 1688），无 Key 时自动 Mock 演示。
        </p>
      </header>

      <div className="grid">
        <section className="panel">
          <h2>目标与约束</h2>
          <div className="field">
            <label>选品问题</label>
            <textarea value={query} onChange={(e) => setQuery(e.target.value)} />
          </div>
          <div className="row">
            <div className="field">
              <label>预算 (€)</label>
              <input type="number" value={budget} onChange={(e) => setBudget(e.target.value)} />
            </div>
            <div className="field">
              <label>单件采购上限 (¥)</label>
              <input type="number" value={maxCost} onChange={(e) => setMaxCost(e.target.value)} />
            </div>
          </div>
          <div className="field">
            <label>目标权重（低成本 / 高利润 / 低风险）</label>
            <div className="weights">
              <input type="number" step="0.05" min="0" max="1" value={lowCost} onChange={(e) => setLowCost(e.target.value)} />
              <input type="number" step="0.05" min="0" max="1" value={highMargin} onChange={(e) => setHighMargin(e.target.value)} />
              <input type="number" step="0.05" min="0" max="1" value={lowRisk} onChange={(e) => setLowRisk(e.target.value)} />
            </div>
          </div>
          <div className="field">
            <label>
              <input type="checkbox" checked={useLive} onChange={(e) => setUseLive(e.target.checked)} /> 尝试 Live 调用 Wenmai API
            </label>
          </div>
          <button className="btn btn-primary" onClick={onStart} disabled={busy}>
            {busy && !state ? "分析中…" : "开始德国站选品分析"}
          </button>
          {error ? <p style={{ color: "var(--bad)" }}>{error}</p> : null}
        </section>

        <section className="panel">
          <div className="status-bar">
            <h2 style={{ margin: 0 }}>流水线进度</h2>
            <div className="meta">
              <span className="chip">状态：{statusLabel}</span>
              {state?.agent_mode ? <span className="chip">Agent：{state.agent_mode === "llm" ? "LLM+LangGraph" : "规则回退"}</span> : null}
              {state?.llm_model ? <span className="chip">模型：{state.llm_model}</span> : null}
              {state?.data_mode ? <span className="chip">数据：{state.data_mode}</span> : null}
              {state?.task_id ? <span className="chip">任务：{state.task_id.slice(0, 8)}</span> : null}
            </div>
          </div>
          <PipelineSteps stepsDone={state?.steps_done || []} currentStep={state?.current_step || ""} status={busy ? "running" : state?.status || "idle"} />
          {state?.ranking?.length ? (
            <>
              <h2>排序结果</h2>
              <RankingTable ranking={state.ranking} />
            </>
          ) : (
            <p style={{ color: "var(--muted)" }}>提交问题后，这里会展示 S1–S7 进度与 Top 候选。</p>
          )}
          <HitlPanel
            state={state}
            selectedIds={selectedIds}
            setSelectedIds={setSelectedIds}
            comments={comments}
            setComments={setComments}
            onApprove={onApprove}
            busy={busy}
          />
        </section>
      </div>

      {state?.agent_notes ? (
        <section className="panel report">
          <h2>Analyst Agent 研判</h2>
          <div className="report-body" style={{ whiteSpace: "pre-wrap" }}>
            {state.agent_notes}
          </div>
        </section>
      ) : null}

      <ReportPanel report={state?.report_markdown} />
    </div>
  );
}
