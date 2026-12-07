import { useState } from "react";
import useSWR from "swr";
import { api } from "../lib/api";
import type { RunDetail, RunSummary, Snapshot } from "./types";

type BaselineState = { snapshot_id: number | null };

export function useLandscape() {
  const snapshots = useSWR<Snapshot[]>("/api/landscape/snapshots", api);
  const baseline = useSWR<BaselineState>("/api/landscape/baseline", api);
  const runs = useSWR<RunSummary[]>("/api/landscape/runs", api);
  const [picked, setPicked] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const activeId = picked ?? runs.data?.[0]?.id ?? null;
  const detail = useSWR<RunDetail>(activeId === null ? null : `/api/landscape/runs/${activeId}`, api);

  async function perform(task: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Something went wrong.");
    } finally {
      setBusy(false);
      await Promise.all([snapshots.mutate(), baseline.mutate(), runs.mutate()]);
    }
  }

  return {
    snapshots: snapshots.data ?? [],
    baselineId: baseline.data?.snapshot_id ?? null,
    runs: runs.data ?? [],
    activeId,
    activeRun: detail.data,
    loadError: snapshots.error?.message || runs.error?.message || "",
    error,
    busy,
    importSnapshot: (body: unknown) =>
      perform(async () => {
        await api("/api/landscape/snapshots", "POST", body);
      }),
    setBaseline: (id: number) =>
      perform(async () => {
        await api(`/api/landscape/baseline/${id}`, "POST");
      }),
    analyze: () =>
      perform(async () => {
        const run = await api("/api/landscape/analyze", "POST");
        setPicked(run.id);
      }),
    loadDemo: () =>
      perform(async () => {
        const baselineSnapshot = await api("/api/landscape/snapshots", "POST", await api("/api/landscape/sample"));
        await api(`/api/landscape/baseline/${baselineSnapshot.id}`, "POST");
        await api("/api/landscape/snapshots", "POST", await api("/api/landscape/sample?changed=true"));
        const run = await api("/api/landscape/analyze", "POST");
        setPicked(run.id);
      }),
    selectRun: setPicked,
  };
}
