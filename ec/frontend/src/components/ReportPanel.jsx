import ReactMarkdown from "react-markdown";

export default function ReportPanel({ report }) {
  if (!report) return null;
  return (
    <section className="panel report">
      <h2>选品报告</h2>
      <div className="report-body">
        <ReactMarkdown>{report}</ReactMarkdown>
      </div>
    </section>
  );
}
