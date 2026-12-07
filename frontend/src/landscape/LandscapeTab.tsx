import DriftTable from "./DriftTable";
import GraphView from "./GraphView";
import RecommendationList from "./RecommendationList";
import ReportPanel from "./ReportPanel";
import RiskPanel from "./RiskPanel";
import SourcesPanel from "./SourcesPanel";
import { useLandscape } from "./useLandscape";
import { card } from "./ui";

function StageArrow() {
  return <div aria-hidden="true" className="py-1 text-center text-lg text-neutral-500">↓</div>;
}

function Stage({ title, note, children }: { title: string; note: string; children: React.ReactNode }) {
  return (
    <section aria-label={title} className={`${card} space-y-3`}>
      <div>
        <h2 className="font-bold">{title}</h2>
        <p className="text-xs text-neutral-400">{note}</p>
      </div>
      {children}
    </section>
  );
}

function Empty({ text }: { text: string }) {
  return <p className="text-sm text-neutral-400">{text}</p>;
}

export default function LandscapeTab() {
  const landscape = useLandscape();
  const run = landscape.activeRun;
  const message = landscape.error || landscape.loadError;

  return (
    <div className="mx-auto max-w-5xl space-y-2">
      <header className="space-y-1">
        <h1 className="text-2xl font-bold">Landscape Intelligence</h1>
        <p className="text-sm text-neutral-400">
          Collect ERP configuration snapshots, baseline them, detect drift, score risk and recommend actions.
        </p>
      </header>
      {message && <p role="alert" className="rounded-lg bg-red-950 p-2 text-sm text-red-300">{message}</p>}

      <Stage title="1. Data sources and collection" note="Snapshots are validated and normalized before they enter the engine. The baseline manager keeps the approved reference.">
        <SourcesPanel
          snapshots={landscape.snapshots}
          baselineId={landscape.baselineId}
          busy={landscape.busy}
          onImport={landscape.importSnapshot}
          onSetBaseline={landscape.setBaseline}
          onAnalyze={landscape.analyze}
          onLoadDemo={landscape.loadDemo}
        />
      </Stage>
      <StageArrow />

      <Stage title="2. Landscape knowledge graph" note="Systems are layered by dependency. Each edge shows whether a relationship was added, removed or kept.">
        {run ? <GraphView graph={run.graph} /> : <Empty text="Run an analysis to build the knowledge graph." />}
      </Stage>
      <StageArrow />

      <Stage title="3. Drift detection" note="Each difference from the baseline is classified by category, with the impact on dependent systems.">
        {run ? <DriftTable findings={run.findings} /> : <Empty text="Run an analysis to detect drift." />}
      </Stage>
      <StageArrow />

      <Stage title="4. Impact and risk scoring" note="Risk combines the change category, system criticality and the number of dependent systems. Runs form the risk history.">
        <RiskPanel runs={landscape.runs} activeId={landscape.activeId} run={run} onSelect={landscape.selectRun} />
      </Stage>
      <StageArrow />

      <Stage title="5. Recommendations" note="Deterministic actions for each category of drift, highest risk first.">
        {run ? <RecommendationList items={run.recommendations} /> : <Empty text="Recommendations appear after an analysis." />}
      </Stage>
      <StageArrow />

      <Stage title="6. Visualization and reporting" note="Reports are stored with each run in PostgreSQL and can be downloaded.">
        <ReportPanel runId={landscape.activeId} />
      </Stage>
    </div>
  );
}
