import RankingTable from "./RankingTable.jsx";

export default function HitlPanel({ state, selectedIds, setSelectedIds, comments, setComments, onApprove, busy }) {
  if (!state || state.status !== "awaiting_human") return null;

  const toggle = (id) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  return (
    <div className="hitl">
      <h2>人工确认（HITL）</h2>
      <p style={{ marginTop: 0, color: "var(--muted)" }}>勾选要继续深挖的候选，确认后生成 7/30 天执行计划。</p>
      <RankingTable ranking={state.ranking || []} selectedIds={selectedIds} onToggle={toggle} />
      <div className="field" style={{ marginTop: 12 }}>
        <label>备注</label>
        <textarea value={comments} onChange={(e) => setComments(e.target.value)} placeholder="例如：更看重低风险，预算再收紧一点" />
      </div>
      <div className="actions">
        <button className="btn btn-secondary" disabled={busy} onClick={onApprove}>
          {busy ? "生成中…" : "确认并生成执行计划"}
        </button>
      </div>
    </div>
  );
}
