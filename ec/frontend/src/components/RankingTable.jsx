export default function RankingTable({ ranking = [], selectedIds, onToggle }) {
  if (!ranking.length) {
    return <p className="loading">等待排序结果…</p>;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {onToggle ? <th>选</th> : null}
            <th>#</th>
            <th>商品</th>
            <th>总分</th>
            <th>拆解</th>
            <th>状态</th>
          </tr>
        </thead>
        <tbody>
          {ranking.map((item, idx) => {
            const veto = Boolean(item.veto_reason);
            const checked = selectedIds?.has(item.candidate_id);
            return (
              <tr key={item.candidate_id}>
                {onToggle ? (
                  <td>
                    <input
                      type="checkbox"
                      disabled={veto}
                      checked={checked}
                      onChange={() => onToggle(item.candidate_id)}
                    />
                  </td>
                ) : null}
                <td>{idx + 1}</td>
                <td>
                  <strong>{item.title_proto}</strong>
                  <div style={{ color: "var(--muted)", fontSize: "0.8rem" }}>{item.summary}</div>
                </td>
                <td>{item.total_score}</td>
                <td>
                  成本 {item.score_breakdown?.low_cost ?? "-"} / 利润 {item.score_breakdown?.high_margin ?? "-"} / 风险{" "}
                  {item.score_breakdown?.low_risk ?? "-"}
                </td>
                <td>
                  {veto ? <span className="badge bad">否决</span> : <span className="badge ok">可推</span>}
                  {veto ? <div style={{ fontSize: "0.78rem", color: "var(--bad)" }}>{item.veto_reason}</div> : null}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
