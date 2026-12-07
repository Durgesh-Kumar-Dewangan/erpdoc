import type { RunDetail, RunSummary } from "./types";
import { BAND_BADGE, btn, card } from "./ui";

type Props = {
  runs: RunSummary[];
  activeId: number | null;
  run: RunDetail | undefined;
  onSelect: (id: number) => void;
};

export default function RiskPanel({ runs, activeId, run, onSelect }: Props) {
  const categories = run ? Object.entries(run.summary.by_category) : [];
  return (
    <div className="space-y-3">
      {run ? (
        <div className="grid gap-3 md:grid-cols-3">
          <div className={card + " space-y-2"}>
            <div className="text-3xl font-extrabold">{run.overall_score}</div>
            <div className="text-xs text-neutral-400">Overall risk score (0 to 100)</div>
            <span className={BAND_BADGE[run.overall_band]}>{run.overall_band}</span>
          </div>
          <div className={card}>
            <div className="text-3xl font-extrabold">{run.summary.findings}</div>
            <div className="text-xs text-neutral-400">
              Drift findings across {run.summary.current_systems} current systems
            </div>
          </div>
          <div className={card}>
            <h3 className="mb-2 text-sm font-bold">By category</h3>
            {categories.length === 0 ? (
              <p className="text-sm text-neutral-400">No drift</p>
            ) : (
              categories.map(([name, count]) => (
                <div key={name} className="flex justify-between text-sm">
                  <span>{name}</span>
                  <span>{count}</span>
                </div>
              ))
            )}
          </div>
        </div>
      ) : (
        <p className="text-sm text-neutral-400">No analysis selected yet.</p>
      )}
      <div className={card}>
        <h3 className="mb-2 text-sm font-bold">Risk history</h3>
        {runs.length === 0 ? (
          <p className="text-sm text-neutral-400">No runs yet.</p>
        ) : (
          <ul className="space-y-1">
            {runs.map((r) => (
              <li key={r.id}>
                <button
                  type="button"
                  aria-pressed={r.id === activeId}
                  onClick={() => onSelect(r.id)}
                  className={`${btn} w-full text-left ${r.id === activeId ? "border-lime-300" : ""}`}
                >
                  Run #{r.id} · score {r.overall_score} ({r.overall_band}) · {r.summary.findings} findings · {new Date(r.created_at).toLocaleString()}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
