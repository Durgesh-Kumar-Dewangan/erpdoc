import type { Recommendation } from "./types";
import { BAND_BADGE, card } from "./ui";

export default function RecommendationList({ items }: { items: Recommendation[] }) {
  if (items.length === 0) {
    return <p className="text-sm text-neutral-400">No recommendations. Nothing needs action against the baseline.</p>;
  }
  return (
    <ol className="space-y-2">
      {items.map((r, index) => (
        <li key={`${r.category}-${index}`} className={`${card} flex flex-col gap-2 md:flex-row md:items-start md:justify-between`}>
          <div className="space-y-1">
            <p className="text-sm">{r.action}</p>
            {r.findings.length > 0 && <p className="text-xs text-neutral-400">Findings: {r.findings.join(", ")}</p>}
          </div>
          <span className={`${BAND_BADGE[r.priority]} shrink-0`}>{r.priority}</span>
        </li>
      ))}
    </ol>
  );
}
