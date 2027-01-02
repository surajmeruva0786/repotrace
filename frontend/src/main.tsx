import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity, AlertTriangle, ArrowDown, ArrowRight, Braces, ChevronRight, CircleDot,
  Code2, FileCode2, FolderGit2, GitBranch, GitCompareArrows, GitCommitHorizontal,
  Layers3, LoaderCircle, Search, Terminal, Waypoints,
} from "lucide-react";
import "./workspace.css";

type SymbolRecord = {
  id: string;
  qualified_name: string;
  kind: string;
  path: string;
  start_line: number;
  end_line: number;
};
type LineRange = { start_line: number; end_line: number };
type Change = { symbol: SymbolRecord; base_lines: LineRange[]; head_lines: LineRange[] };
type Edge = { source_id: string; target_id: string; kind: string; path: string; line: number; column: number };
type Affected = { symbol: SymbolRecord; classification: "direct" | "indirect"; distance: number; evidence: Edge[] };
type Diagnostic = { path: string; reason: string; line: number | null; reference: string | null };
type Report = {
  schema_version: 1;
  complete: boolean;
  base_commit: string;
  head_commit: string;
  depth: number;
  changed_paths: { path: string; status: string }[];
  changed_symbols: Change[];
  removed_symbols: SymbolRecord[];
  affected_symbols: Affected[];
  diagnostics: Diagnostic[];
};
type Comparison = { report: Report; labels: Record<string, string> };
type Result = { type: "changed"; change: Change } | { type: "direct" | "indirect"; affected: Affected };
type Filter = "all" | Result["type"];
const filters: { key: Filter; label: string }[] = [
  { key: "all", label: "All" }, { key: "changed", label: "Changed" },
  { key: "direct", label: "Direct" }, { key: "indirect", label: "Indirect" },
];

function symbolOf(result: Result) {
  return result.type === "changed" ? result.change.symbol : result.affected.symbol;
}

function Location({ children }: { children: string }) {
  return <span className="location"><FileCode2 size={13} aria-hidden="true" />{children}</span>;
}

function rangeLabel(range: LineRange) {
  return range.start_line === range.end_line ? String(range.start_line) : `${range.start_line}–${range.end_line}`;
}

function Evidence({ result, comparison }: { result: Result | undefined; comparison: Comparison }) {
  if (!result) {
    return <div className="blank"><Waypoints size={25} /><p>Select a symbol to inspect its evidence.</p></div>;
  }
  const symbol = symbolOf(result);
  return (
    <div className="evidence-body">
      <div className="selection">
        <span className={`pill ${result.type}`}>{result.type}</span>
        <strong>{symbol.qualified_name}</strong>
        <Location>{`${symbol.path}:${symbol.start_line}`}</Location>
      </div>
      {result.type === "changed" ? (
        <div className="changes">
          <h3>Changed lines</h3>
          {[
            { name: "Base", commit: comparison.report.base_commit, ranges: result.change.base_lines },
            { name: "Head", commit: comparison.report.head_commit, ranges: result.change.head_lines },
          ].map(({ name, commit, ranges }) => (
            <div className="change-line" key={name}>
              <span>{name} <code>{commit.slice(0, 7)}</code></span>
              <span>{ranges.length ? ranges.map(rangeLabel).join(", ") : "No changed lines"}</span>
            </div>
          ))}
        </div>
      ) : (
        <div className="path-panel">
          <h3>Shortest path <span>{result.affected.distance} {result.affected.distance === 1 ? "edge" : "edges"}</span></h3>
          <ol className="path-list">
            {result.affected.evidence.map((edge, index) => (
              <li key={index}>
                <div className="path-node"><CircleDot size={15} /> <code>{comparison.labels[edge.source_id]}</code></div>
                <div className="path-edge">
                  <ArrowDown size={15} aria-hidden="true" />
                  <div><span className="edge-kind">{edge.kind}</span>
                    <Location>{`${edge.path}:${edge.line}:${edge.column}`}</Location>
                  </div>
                </div>
              </li>
            ))}
            <li className="path-node path-target">
              <GitCommitHorizontal size={15} />
              <code>{comparison.labels[result.affected.evidence.at(-1)!.target_id]}</code>
              <span className="pill changed">Changed</span>
            </li>
          </ol>
        </div>
      )}
    </div>
  );
}

function Workspace() {
  const [repository, setRepository] = useState("");
  const [base, setBase] = useState("HEAD~1");
  const [head, setHead] = useState("HEAD");
  const [depth, setDepth] = useState("3");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [comparison, setComparison] = useState<Comparison>();
  const [filter, setFilter] = useState<Filter>("all");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState("");

  useEffect(() => {
    fetch("/api/repository")
      .then((response) => {
        if (!response.ok) throw new Error();
        return response.json() as Promise<{ name: string }>;
      })
      .then(({ name }) => setRepository(name))
      .catch(() => setError("Could not reach the local RepoTrace service."));
  }, []);

  async function compare(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      const response = await fetch("/api/impact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ base, head, depth: Number(depth) }),
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(typeof payload.detail === "string" ? payload.detail : "Check the revisions and depth.");
      }
      if (payload.report?.schema_version !== 1) throw new Error("The service returned an unsupported report.");
      const next: Comparison = payload;
      setComparison(next);
      setFilter("all");
      setSearch("");
      setSelected(next.report.affected_symbols[0]?.symbol.id ?? next.report.changed_symbols[0]?.symbol.id ?? "");
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Could not complete the comparison.");
    } finally {
      setPending(false);
    }
  }

  const report = comparison?.report;
  const results: Result[] = report ? [
    ...report.changed_symbols.map((change): Result => ({ type: "changed", change })),
    ...report.affected_symbols.map((affected): Result => ({ type: affected.classification, affected })),
  ] : [];
  const matches = results.filter((result) => {
    const symbol = symbolOf(result);
    return (filter === "all" || result.type === filter)
      && `${symbol.qualified_name} ${symbol.path}`.toLowerCase().includes(search.trim().toLowerCase());
  });
  const active = matches.find((result) => symbolOf(result).id === selected) ?? matches[0];
  const direct = report?.affected_symbols.filter((item) => item.classification === "direct").length ?? 0;

  return (
    <>
      <header className="topbar">
        <div className="top-inner">
          <div className="brand"><span className="brand-icon"><Waypoints size={19} /></span>RepoTrace</div>
          <span className="top-divider" />
          <span className="top-page">Impact workspace</span>
          <div className="local"><span />Local workspace</div>
        </div>
      </header>
      <main>
        <div className="intro">
          <div className="breadcrumb"><FolderGit2 size={15} /><span>{repository || "Repository"}</span><ChevronRight size={14} />Impact</div>
          <h1>Commit impact</h1>
          <p>Compare two commits and trace which Python symbols may be affected.</p>
        </div>
        <section className="panel compare-panel" aria-labelledby="comparison-heading">
          <h2 id="comparison-heading"><GitCompareArrows size={17} /> Compare commits</h2>
          <form onSubmit={compare}>
            <label>Base revision<div className="field"><GitBranch size={16} /><input required maxLength={256} value={base} onChange={(e) => setBase(e.target.value)} /></div></label>
            <ArrowRight className="form-arrow" size={17} aria-hidden="true" />
            <label>Head revision<div className="field"><GitBranch size={16} /><input required maxLength={256} value={head} onChange={(e) => setHead(e.target.value)} /></div></label>
            <label className="depth">Depth<div className="field"><Layers3 size={15} /><input required type="number" min={0} max={10} value={depth} onChange={(e) => setDepth(e.target.value)} /></div></label>
            <button type="submit" className="primary" disabled={pending || !repository}>
              {pending ? <LoaderCircle className="spin" size={16} /> : <GitCompareArrows size={16} />}
              {pending ? "Comparing…" : "Compare commits"}
            </button>
          </form>
          {error && <p className="error" role="alert"><AlertTriangle size={16} />{error}</p>}
        </section>
        {!report || !comparison ? (
          <section className="panel empty-workspace">
            <span className="empty-icon"><Waypoints size={27} /></span>
            <h2>{pending ? "Comparing commits…" : "No comparison yet"}</h2>
            <p>{pending ? "RepoTrace is reading the commit snapshots." : "Compare two revisions to see changed symbols and their dependents."}</p>
          </section>
        ) : (
          <>
            <div className="report-meta">
              <span><GitCommitHorizontal size={17} /><code title={report.base_commit}>{report.base_commit.slice(0, 7)}</code>
                <ArrowRight size={13} /><code title={report.head_commit}>{report.head_commit.slice(0, 7)}</code></span>
              <span className={report.complete ? "coverage" : "coverage partial"}><i />{report.complete ? "Source scan complete" : "Partial source scan"}</span>
            </div>
            <div className="summary" aria-label="Comparison summary">
              {[
                { icon: FileCode2, label: "Changed files", value: report.changed_paths.length, tone: "neutral" },
                { icon: GitCommitHorizontal, label: "Changed symbols", value: report.changed_symbols.length, tone: "changed" },
                { icon: Activity, label: "Direct dependents", value: direct, tone: "direct" },
                { icon: Waypoints, label: "Indirect dependents", value: report.affected_symbols.length - direct, tone: "indirect" },
              ].map(({ icon: Icon, label, value, tone }) => <div className="panel metric" key={label}>
                <span className={`metric-icon ${tone}`}><Icon size={17} /></span><div><span>{label}</span><strong>{value}</strong></div>
              </div>)}
            </div>
            <div className="results-grid">
              <section className="panel results-panel" aria-labelledby="results-heading">
                <div className="panel-title"><h2 id="results-heading"><Braces size={18} /> Symbols</h2><span>{results.length}</span></div>
                <div className="result-tools">
                  <div className="filters" aria-label="Filter symbols">
                    {filters.map(({ key, label }) => <button key={key} type="button" aria-pressed={key === filter} onClick={() => setFilter(key)}>{label}</button>)}
                  </div>
                  <label className="field search"><Search size={15} /><input aria-label="Search symbols" placeholder="Search symbols or files" value={search} onChange={(e) => setSearch(e.target.value)} /></label>
                </div>
                <ul className="symbol-list">
                  {matches.map((item) => {
                    const symbol = symbolOf(item);
                    return <li key={symbol.id}><button type="button" aria-pressed={active === item} onClick={() => setSelected(symbol.id)}>
                      <Code2 size={16} className="symbol-icon" />
                      <span className="row-name"><strong>{symbol.qualified_name}</strong><small>{symbol.path}:{symbol.start_line}</small></span>
                      <span className={`pill ${item.type}`}>{item.type}</span>
                      <ChevronRight size={15} className="row-chevron" />
                    </button></li>;
                  })}
                </ul>
                {!matches.length && <div className="blank"><p>{results.length ? "No symbols match these filters." : "No changed or affected symbols found."}</p></div>}
              </section>
              <section className="panel evidence-panel" aria-labelledby="evidence-heading">
                <div className="panel-title"><h2 id="evidence-heading"><Waypoints size={18} /> Source evidence</h2></div>
                <Evidence result={active} comparison={comparison} />
              </section>
            </div>
            {(report.diagnostics.length > 0 || report.removed_symbols.length > 0) && (
              <details className="panel diagnostics" open={!report.complete}>
                <summary><AlertTriangle size={16} /> Diagnostics <span>{report.diagnostics.length}</span>
                  {report.removed_symbols.length > 0 && <small>{report.removed_symbols.length} removed</small>}
                </summary>
                {report.removed_symbols.length > 0 && <ul aria-label="Removed symbols">
                  {report.removed_symbols.map((symbol) => <li key={symbol.id}><code>{symbol.qualified_name}</code> <Location>{`${symbol.path}:${symbol.start_line}–${symbol.end_line}`}</Location></li>)}
                </ul>}
                {report.diagnostics.length > 0 && <ul aria-label="Diagnostics">
                  {report.diagnostics.map((item, index) => <li key={index}>
                    <code>{item.reason}</code> <Location>{item.line ? `${item.path}:${item.line}` : item.path}</Location>
                    {item.reference && <span>{item.reference}</span>}
                  </li>)}
                </ul>}
              </details>
            )}
          </>
        )}
        <footer><Terminal size={14} /> RepoTrace <span>•</span> Static Python analysis</footer>
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<Workspace />);
