import type { GraphEdge, GraphNode } from "./types";

const NODE_W = 168;
const NODE_H = 52;
const COLUMN_W = NODE_W + 32;
const ROW_H = 104;
const PAD = 24;

const NODE_STROKE: Record<GraphNode["status"], string> = {
  added: "#d9f99d",
  removed: "#f87171",
  changed: "#fbbf24",
  unchanged: "#737373",
};
const EDGE_STROKE: Record<GraphEdge["status"], string> = {
  added: "#d9f99d",
  removed: "#f87171",
  unchanged: "#525252",
};
const LEGEND: [GraphNode["status"], string][] = [
  ["unchanged", "Unchanged"],
  ["changed", "Drifted"],
  ["added", "Added"],
  ["removed", "Removed"],
];

function shorten(text: string, max = 22) {
  return text.length > max ? `${text.slice(0, max - 1)}…` : text;
}

export default function GraphView({ graph }: { graph: { nodes: GraphNode[]; edges: GraphEdge[] } }) {
  if (graph.nodes.length === 0) return <p className="text-sm text-neutral-400">The landscape has no systems.</p>;

  const depth = Math.max(...graph.nodes.map((n) => n.layer)) + 1;
  const rows = Array.from({ length: depth }, (_, layer) =>
    graph.nodes.filter((n) => n.layer === layer).sort((a, b) => a.name.localeCompare(b.name)),
  );
  const columns = Math.max(...rows.map((r) => r.length), 1);
  const width = columns * COLUMN_W + PAD * 2;
  const height = depth * ROW_H + PAD * 2;

  const position = new Map<string, { x: number; y: number }>();
  rows.forEach((row, layer) => {
    const offset = (width - row.length * COLUMN_W) / 2;
    row.forEach((node, index) => {
      position.set(node.id, { x: offset + index * COLUMN_W + 16, y: PAD + layer * ROW_H });
    });
  });

  return (
    <figure className="space-y-3">
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-labelledby="landscape-graph-title" className="w-full">
        <title id="landscape-graph-title">Landscape dependency graph, consumers above the systems they depend on</title>
        <defs>
          <marker id="landscape-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
            <path d="M0,0 L8,4 L0,8 z" fill="#737373" />
          </marker>
        </defs>
        {graph.edges.map((edge) => {
          const from = position.get(edge.from);
          const to = position.get(edge.to);
          if (!from || !to) return null;
          return (
            <line
              key={`${edge.from}->${edge.to}`}
              x1={from.x + NODE_W / 2}
              y1={from.y + NODE_H}
              x2={to.x + NODE_W / 2}
              y2={to.y}
              stroke={EDGE_STROKE[edge.status]}
              strokeWidth={2}
              strokeDasharray={edge.status === "removed" ? "6 4" : undefined}
              markerEnd="url(#landscape-arrow)"
            />
          );
        })}
        {graph.nodes.map((node) => {
          const at = position.get(node.id);
          if (!at) return null;
          return (
            <g key={node.id}>
              <rect x={at.x} y={at.y} width={NODE_W} height={NODE_H} rx={12} fill="#171717" stroke={NODE_STROKE[node.status]} strokeWidth={2} />
              <text x={at.x + NODE_W / 2} y={at.y + 22} textAnchor="middle" fill="#f5f5f5" fontSize={12} fontWeight={700}>
                {shorten(node.name)}
              </text>
              <text x={at.x + NODE_W / 2} y={at.y + 39} textAnchor="middle" fill="#a3a3a3" fontSize={11}>
                {`criticality ${node.criticality} · ${node.status}`}
              </text>
            </g>
          );
        })}
      </svg>
      <figcaption className="flex flex-wrap gap-4 text-xs text-neutral-400">
        {LEGEND.map(([status, label]) => (
          <span key={status} className="inline-flex items-center gap-2">
            <span aria-hidden="true" className="size-3 rounded-sm border-2" style={{ borderColor: NODE_STROKE[status] }} />
            {label}
          </span>
        ))}
        <span>Dashed red arrows are removed dependencies.</span>
      </figcaption>
    </figure>
  );
}
