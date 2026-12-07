export type Band = "critical" | "high" | "medium" | "low" | "none";

export type Snapshot = {
  id: number;
  source: string;
  captured_at: string;
  system_count: number;
  created_at: string;
};

export type Finding = {
  id: string;
  category: string;
  system: string;
  field: string;
  before: string | null;
  after: string | null;
  summary: string;
  impact: string[];
  risk_score: number;
  risk_band: Band;
};

export type Recommendation = {
  category: string;
  priority: Band;
  action: string;
  findings: string[];
  highest_risk: number;
};

export type GraphNode = {
  id: string;
  name: string;
  criticality: number;
  layer: number;
  status: "added" | "removed" | "changed" | "unchanged";
  risk_score: number;
};

export type GraphEdge = {
  from: string;
  to: string;
  status: "added" | "removed" | "unchanged";
};

export type RunSummary = {
  id: number;
  overall_score: number;
  overall_band: Band;
  summary: RunStats;
  baseline_snapshot_id: number;
  current_snapshot_id: number;
  created_at: string;
};

export type RunStats = {
  baseline_systems: number;
  current_systems: number;
  findings: number;
  by_category: Record<string, number>;
};

export type RunDetail = RunSummary & {
  recommendations: Recommendation[];
  graph: { nodes: GraphNode[]; edges: GraphEdge[] };
  findings: Finding[];
};
