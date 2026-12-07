import type { Finding } from "./types";
import { BAND_BADGE } from "./ui";

const HEADERS = ["ID", "Risk", "Category", "System", "Field", "Change", "Dependents"];

function show(value: string | null) {
  return value === null ? "none" : value;
}

export default function DriftTable({ findings }: { findings: Finding[] }) {
  if (findings.length === 0) {
    return <p className="text-sm text-neutral-400">No drift detected. The current landscape matches the baseline.</p>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px] text-left text-sm">
        <caption className="sr-only">Baseline drift findings, highest risk first</caption>
        <thead className="text-xs text-neutral-400">
          <tr>
            {HEADERS.map((h) => (
              <th key={h} scope="col" className="border-b border-neutral-800 px-2 py-2 font-medium">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {findings.map((f) => (
            <tr key={f.id} className="border-b border-neutral-800 align-top">
              <td className="px-2 py-2 font-mono text-xs">{f.id}</td>
              <td className="px-2 py-2">
                <span className={BAND_BADGE[f.risk_band]}>{f.risk_score} {f.risk_band}</span>
              </td>
              <td className="px-2 py-2">{f.category}</td>
              <td className="px-2 py-2">{f.system}</td>
              <td className="px-2 py-2 font-mono text-xs">{f.field}</td>
              <td className="px-2 py-2">
                <span className="text-neutral-400">{f.summary}</span>
                <br />
                <span className="font-mono text-xs">{show(f.before)} → {show(f.after)}</span>
              </td>
              <td className="px-2 py-2">{f.impact.length > 0 ? f.impact.join(", ") : "None"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
