import { useState } from "react";
import type { Snapshot } from "./types";
import { btn, pri } from "./ui";

type Props = {
  snapshots: Snapshot[];
  baselineId: number | null;
  busy: boolean;
  onImport: (body: unknown) => void;
  onSetBaseline: (id: number) => void;
  onAnalyze: () => void;
  onLoadDemo: () => void;
};

export default function SourcesPanel({ snapshots, baselineId, busy, onImport, onSetBaseline, onAnalyze, onLoadDemo }: Props) {
  const [text, setText] = useState("");
  const [parseError, setParseError] = useState("");

  function importText() {
    let body: unknown;
    try {
      body = JSON.parse(text);
    } catch {
      setParseError("The text is not valid JSON.");
      return;
    }
    setParseError("");
    onImport(body);
  }

  async function loadFile(file: File | undefined) {
    if (file) setText(await file.text());
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        <button type="button" className={pri} disabled={busy} onClick={onLoadDemo}>Load demo landscape</button>
        <button type="button" className={btn} disabled={busy || baselineId === null || snapshots.length === 0} onClick={onAnalyze}>
          Analyze latest against baseline
        </button>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="space-y-2">
          <label htmlFor="snapshot-json" className="text-sm font-bold">Paste a snapshot (JSON)</label>
          <textarea
            id="snapshot-json"
            rows={8}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder='{"source": "erp-prod", "systems": [...], "dependencies": [...]}'
            className="w-full rounded-lg bg-neutral-800 p-2 font-mono text-xs"
          />
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" className={btn} disabled={busy || !text.trim()} onClick={importText}>Import snapshot</button>
            <label className={`${btn} cursor-pointer focus-within:ring-2 focus-within:ring-lime-300`}>
              Choose JSON file
              <input type="file" accept="application/json,.json" className="sr-only" onChange={(e) => void loadFile(e.target.files?.[0])} />
            </label>
          </div>
          {parseError && <p role="alert" className="text-sm text-amber-300">{parseError}</p>}
        </div>
        <div className="space-y-2">
          <h3 className="text-sm font-bold">Imported snapshots</h3>
          {snapshots.length === 0 ? (
            <p className="text-sm text-neutral-400">No snapshots yet. Load the demo or import your own.</p>
          ) : (
            <ul className="space-y-2">
              {snapshots.map((s) => (
                <li key={s.id} className="flex items-center justify-between gap-2 rounded-lg border border-neutral-800 p-2 text-sm">
                  <span>
                    <span className="font-mono text-xs text-neutral-400">#{s.id}</span> {s.source} · {s.system_count} systems · {new Date(s.captured_at).toLocaleDateString()}
                  </span>
                  {s.id === baselineId ? (
                    <span className="text-xs font-bold text-lime-300">Baseline</span>
                  ) : (
                    <button type="button" className={btn} disabled={busy} onClick={() => onSetBaseline(s.id)}>Set baseline</button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
