const STEPS = [
  { id: "S1_market_research", label: "S1 市场需求调研", aliases: ["S1_market_research"] },
  { id: "S2_discover_candidates", label: "S2 候选品发现", aliases: ["S2_discover_candidates"] },
  { id: "S3_competition", label: "S3 竞争分析", aliases: ["S3_competition"] },
  { id: "S4_supply", label: "S4 供应链分析", aliases: ["S4_supply", "S4_S5_supply_profit"] },
  { id: "S5_profit", label: "S5 利润测算", aliases: ["S5_profit", "S4_S5_supply_profit"] },
  { id: "S6_risk", label: "S6 风险评估", aliases: ["S6_risk"] },
  { id: "S7_rank", label: "S7 选品排序", aliases: ["S7_rank"] },
  { id: "S8_action_plan", label: "S8 执行计划", aliases: ["S8_action_plan"] },
];

export default function PipelineSteps({ stepsDone = [], currentStep = "", status = "idle" }) {
  const done = new Set(stepsDone);
  return (
    <div className="steps">
      {STEPS.map((step) => {
        const finished = step.aliases.some((a) => done.has(a));
        const active = !finished && step.aliases.some((a) => currentStep === a || currentStep.includes(a));
        return (
          <div key={step.id} className={`step ${finished ? "done" : ""} ${active && status === "running" ? "active" : ""}`}>
            <span className="dot" />
            <span>{step.label}</span>
          </div>
        );
      })}
    </div>
  );
}
