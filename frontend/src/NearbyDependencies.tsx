import { useEffect, useId, useState } from "react";
import { ArrowDown, ArrowUp, ChevronDown, FileCode2 } from "lucide-react";
import type { Edge } from "./EvidenceGraph";

type Neighbor = {
  symbol: { id: string; qualified_name: string };
  evidence: [Edge];
};
type Neighborhood = { complete: boolean; dependencies: Neighbor[]; dependents: Neighbor[] };
const pageSize = 6;

function Branch({ items, incoming, nodeName, pathIds }: {
  items: Neighbor[];
  incoming: boolean;
  nodeName: string;
  pathIds: string[];
}) {
  const [visible, setVisible] = useState(pageSize);
  const Arrow = incoming ? ArrowUp : ArrowDown;
  return (
    <div className="neighbor-branch">
      <h4>{incoming ? "Dependents" : "Dependencies"} <span>{items.length}</span></h4>
      {items.length === 0 ? (
        <p className="neighbor-empty">{incoming ? "No incoming edges found." : "No outgoing edges found."}</p>
      ) : (
        <ul>
          {items.slice(0, visible).map(({ symbol, evidence: [edge] }) => {
            const [source, target] = incoming ? [symbol.qualified_name, nodeName] : [nodeName, symbol.qualified_name];
            return (
              <li key={symbol.id}>
                <details className="neighbor">
                  <summary>
                    <Arrow size={14} aria-hidden="true" />
                    <code>{symbol.qualified_name}</code>
                    <span className={`relationship ${edge.kind === "CALLS" ? "call" : "import"}`}>{edge.kind}</span>
                    {pathIds.includes(symbol.id) && <span className="on-path">On path</span>}
                    <ChevronDown size={13} className="neighbor-chevron" aria-hidden="true" />
                  </summary>
                  <div className="neighbor-evidence">
                    <code>{source} → {target}</code>
                    <span className="location"><FileCode2 size={13} aria-hidden="true" />{edge.path}:{edge.line}:{edge.column}</span>
                  </div>
                </details>
              </li>
            );
          })}
        </ul>
      )}
      {visible < items.length && (
        <button type="button" className="inspect-symbol" onClick={() => setVisible(visible + pageSize)}>
          Show more {incoming ? "dependents" : "dependencies"}
        </button>
      )}
    </div>
  );
}

export default function NearbyDependencies({ head, nodeId, nodeName, pathIds }: {
  head: string;
  nodeId: string;
  nodeName: string;
  pathIds: string[];
}) {
  const panelId = useId();
  const [expanded, setExpanded] = useState(false);
  const [result, setResult] = useState<Neighborhood>();
  const [error, setError] = useState("");

  useEffect(() => {
    if (!expanded) return;
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch("/api/neighborhood", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ head, symbol_id: nodeId }),
          signal: controller.signal,
        });
        const payload = await response.json();
        if (!response.ok) {
          throw new Error(typeof payload.detail === "string" ? payload.detail : "Could not load nearby dependencies.");
        }
        if (!controller.signal.aborted) setResult(payload);
      } catch (problem) {
        if (!controller.signal.aborted) {
          setError(problem instanceof Error ? problem.message : "Could not load nearby dependencies.");
        }
      }
    }
    void load();
    return () => controller.abort();
  }, [expanded, head, nodeId]);

  return (
    <div className="neighborhood">
      <button type="button" className="neighborhood-toggle" aria-expanded={expanded} aria-controls={panelId}
        onClick={() => {
          setResult(undefined);
          setError("");
          setExpanded(!expanded);
        }}>
        <ChevronDown size={15} aria-hidden="true" />
        {expanded ? "Collapse nearby dependencies" : "Expand nearby dependencies"}
      </button>
      <div className="neighbor-content" id={panelId} hidden={!expanded}>
        {error && <p className="error" role="alert">{error}</p>}
        {expanded && !error && !result && <p className="neighbor-empty" role="status">Loading nearby dependencies…</p>}
        {result && (
          <>
            {!result.complete && <p className="neighbor-coverage">Neighbors reflect a partial head scan.</p>}
            <Branch items={result.dependencies} nodeName={nodeName} pathIds={pathIds} incoming={false} />
            <Branch items={result.dependents} nodeName={nodeName} pathIds={pathIds} incoming />
          </>
        )}
      </div>
    </div>
  );
}
