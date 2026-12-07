import { useState } from "react";
import useSWR from "swr";
import { api } from "../lib/api";
import { btn, card } from "./ui";

type ReportResponse = { format: "md"; content: string };

export default function ReportPanel({ runId }: { runId: number | null }) {
  const report = useSWR<ReportResponse>(runId === null ? null : `/api/landscape/runs/${runId}/report?fmt=md`, api);
  const [error, setError] = useState("");

  async function download(fmt: "md" | "json") {
    if (runId === null) return;
    setError("");
    try {
      const data = await api(`/api/landscape/runs/${runId}/report?fmt=${fmt}`);
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([data.content], { type: fmt === "md" ? "text/markdown" : "application/json" }));
      link.download = `erp-landscape-run-${runId}.${fmt}`;
      link.click();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Download failed.");
    }
  }

  if (runId === null) return <p className="text-sm text-neutral-400">Run an analysis to generate a report.</p>;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        <button type="button" className={btn} onClick={() => void download("md")}>Download Markdown</button>
        <button type="button" className={btn} onClick={() => void download("json")}>Download JSON</button>
      </div>
      {error && <p role="alert" className="text-sm text-amber-300">{error}</p>}
      {report.error ? (
        <p role="alert" className="text-sm text-amber-300">{report.error.message}</p>
      ) : (
        <pre className={`${card} max-h-96 overflow-auto whitespace-pre-wrap text-xs`}>
          {report.data?.content ?? "Loading report…"}
        </pre>
      )}
    </div>
  );
}
