"""Measure the installed CLI on the pinned Requests demo checkout."""

import argparse
import json
import os
import statistics
import subprocess
import sysconfig
from collections import Counter
from pathlib import Path
from time import perf_counter

BASE = "b25c87d7cb8d6a18a37fa12442b5f883f9e41741"
SAMPLES = 5


def measure(executable, *args):
    def run():
        start = perf_counter()
        result = subprocess.run(
            [str(executable), *args], capture_output=True, check=True, timeout=60,
        )
        return result.stdout, (perf_counter() - start) * 1000

    warmup, _ = run()
    samples = [run() for _ in range(SAMPLES)]
    if any(output != warmup for output, _ in samples):
        raise ValueError(f"{args[0]} emitted inconsistent JSON")
    times = [elapsed for _, elapsed in samples]
    return json.loads(warmup), {
        "median_ms": round(statistics.median(times), 1),
        "min_ms": round(min(times), 1),
        "max_ms": round(max(times), 1),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("head", help="Commit ID of the checked-out demo edit")
    args = parser.parse_args()
    checkout = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=args.repository, timeout=15, text=True,
    ).strip()
    if checkout != args.head:
        parser.error("check out the specified demo head before running the benchmark")
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=args.repository, timeout=15):
        parser.error("the demo checkout must be clean")

    name = "repotrace.exe" if os.name == "nt" else "repotrace"
    executable = Path(sysconfig.get_path("scripts")) / name
    path = str(args.repository)
    index, index_time = measure(executable, "index", path, "--json")
    query, query_time = measure(executable, "dependents", path, "requests.api.request", "--json")
    impact, impact_time = measure(executable, "impact", path, "--base", BASE, "--head", args.head, "--json")
    changed = [item["symbol"]["qualified_name"] for item in impact["changed_symbols"]]
    if not all(report["complete"] for report in (index, query, impact)) or changed != ["requests.api.request"]:
        raise ValueError("expected complete reports and one change to requests.api.request")
    affected = {item["symbol"]["qualified_name"]: item for item in impact["affected_symbols"]}
    get = affected["requests.api.get"]
    if get["classification"] != "direct" or get["distance"] != 1:
        raise ValueError("expected requests.api.get as a direct dependent")
    reasons = Counter(item["reason"] for item in index["diagnostics"])
    print(json.dumps({
        "base": impact["base_commit"], "head": impact["head_commit"],
        "timings": {"index": index_time, "dependents": query_time, "impact": impact_time},
        "python_files": sum(node["kind"] == "module" for node in index["nodes"]),
        "symbols": len(index["nodes"]), "edges": Counter(edge["kind"] for edge in index["edges"]),
        "diagnostics": reasons, "query_results": len(query["results"]),
        "changed_paths": impact["changed_paths"], "changed_symbols": changed,
        "affected": Counter(item["classification"] for item in affected.values()),
        "evidence": get["evidence"],
    }, indent=2))


if __name__ == "__main__":
    main()
