import { useState } from "react";
import { ArrowDown, ArrowRight, CircleDot, FileCode2, GitCommitHorizontal } from "lucide-react";
import NearbyDependencies from "./NearbyDependencies";

export type Edge = {
  source_id: string;
  target_id: string;
  kind: string;
  path: string;
  line: number;
  column: number;
};

type Selection = { kind: "node" | "edge"; index: number };

type Props = {
  edges: Edge[];
  labels: Record<string, string>;
  origin: "direct" | "indirect";
  head: string;
  onInspectSymbol: (id: string) => void;
};

function location(edge: Edge) {
  return `${edge.path}:${edge.line}:${edge.column}`;
}

export default function EvidenceGraph({ edges, labels, origin, head, onInspectSymbol }: Props) {
  const [selected, setSelected] = useState<Selection>({ kind: "node", index: 0 });
  const last = edges.at(-1);
  if (!last) return <p className="graph-empty">No source-backed path is available.</p>;

  const nodeIds = [...edges.map((edge) => edge.source_id), last.target_id];
  const nodeId = nodeIds[selected.index];
  const edge = edges[selected.index];
  const isSelected = (kind: Selection["kind"], index: number) =>
    selected.kind === kind && selected.index === index;

  return (
    <section className="evidence-graph" aria-label="Evidence graph">
      <div className="graph-heading">
        <h3>Shortest path</h3>
        <span>{edges.length} {edges.length === 1 ? "edge" : "edges"}</span>
      </div>
      <ol className="graph-route" aria-label="Dependency path from dependent to changed symbol">
        {nodeIds.map((id, index) => {
          const outgoing = edges[index];
          const terminal = index === edges.length;
          const tone = terminal ? "changed" : index === 0 ? origin : undefined;
          const Icon = terminal ? GitCommitHorizontal : CircleDot;
          return (
            <li className="graph-step" key={id}>
              <button type="button" className={`graph-node ${tone ?? ""}`}
                aria-pressed={isSelected("node", index)}
                onClick={() => setSelected({ kind: "node", index })}>
                <span className="graph-node-icon"><Icon size={16} aria-hidden="true" /></span>
                <code>{labels[id]}</code>
                {tone && <span className={`pill ${tone}`}>{tone}</span>}
              </button>
              {outgoing && (
                <div className="graph-link">
                  <ArrowDown size={16} aria-hidden="true" />
                  <button type="button" className={`graph-edge ${outgoing.kind === "CALLS" ? "call" : "import"}`}
                    aria-label={`${outgoing.kind} from ${labels[id]} to ${labels[outgoing.target_id]} at ${location(outgoing)}`}
                    aria-pressed={isSelected("edge", index)}
                    onClick={() => setSelected({ kind: "edge", index })}>
                    <span>{outgoing.kind}</span>
                    <code>{location(outgoing)}</code>
                  </button>
                </div>
              )}
            </li>
          );
        })}
      </ol>
      <div className="graph-detail" aria-live="polite">
        {selected.kind === "edge" ? (
          <>
            <h4>{edge.kind === "CALLS" ? "Call site" : "Import site"}</h4>
            <div className="graph-endpoints"><code>{labels[edge.source_id]}</code>
              <ArrowRight size={13} aria-hidden="true" /><code>{labels[edge.target_id]}</code></div>
            <span className="location"><FileCode2 size={13} aria-hidden="true" />{location(edge)}</span>
          </>
        ) : (
          <>
            <h4>{selected.index === 0 ? "Dependent symbol" : selected.index === edges.length ? "Changed symbol" : "Intermediate symbol"}</h4>
            <code>{labels[nodeId]}</code>
            {selected.index > 0 && (
              <button type="button" className="inspect-symbol" onClick={() => onInspectSymbol(nodeId)}>
                Inspect symbol <ArrowRight size={13} aria-hidden="true" />
              </button>
            )}
          </>
        )}
      </div>
      {selected.kind === "node" && (
        <NearbyDependencies key={nodeId} head={head} nodeId={nodeId} nodeName={labels[nodeId]} pathIds={nodeIds} />
      )}
    </section>
  );
}
