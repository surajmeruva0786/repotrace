"""Serve RepoTrace's local impact workspace."""

import argparse
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints
from starlette.middleware.trustedhost import TrustedHostMiddleware

from repotrace.changes import compare_commits, index_commit
from repotrace.git_snapshots import GitSnapshotError
from repotrace.graph import build_graph
from repotrace.impact import build_impact
from repotrace.traversal import traverse

Revision = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=256)]


class Comparison(BaseModel, extra="forbid"):
    base: Revision
    head: Revision
    depth: int = Field(default=3, ge=0, le=10)


class Neighborhood(BaseModel, extra="forbid"):
    head: str = Field(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
    symbol_id: str = Field(min_length=1)


def require_local_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Use the local RepoTrace workspace.")


def create_app(repository: Path, frontend: Path) -> FastAPI:
    app = FastAPI(title="RepoTrace", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.get("/api/repository")
    def repository_info() -> dict[str, str]:
        return {"name": repository.name or repository.anchor}

    @app.post("/api/impact")
    def impact(comparison: Comparison, request: Request) -> dict[str, object]:
        require_local_origin(request)
        try:
            changes = compare_commits(repository, comparison.base, comparison.head)
        except (GitSnapshotError, OSError) as error:
            raise HTTPException(
                422, "Git could not compare those revisions. Check the repository and commit references."
            ) from error
        impact_report = build_impact(changes, comparison.depth)
        evidence_ids = {
            node_id
            for result in impact_report.affected
            for edge in result.evidence
            for node_id in (edge.source_id, edge.target_id)
        }
        return {
            "report": impact_report.to_report(),
            "labels": {node_id: impact_report.graph.nodes[node_id].qualified_name
                       for node_id in sorted(evidence_ids)},
        }

    @app.post("/api/neighborhood")
    def neighborhood(selection: Neighborhood, request: Request) -> dict[str, object]:
        require_local_origin(request)
        try:
            graph = build_graph(index_commit(repository, selection.head))
        except (GitSnapshotError, OSError) as error:
            raise HTTPException(422, "Git could not read the comparison's head commit.") from error
        if selection.symbol_id not in graph.nodes:
            raise HTTPException(404, "The selected symbol is unavailable in the head snapshot.")
        seeds = (selection.symbol_id,)
        return {
            "head_commit": selection.head,
            "complete": graph.complete,
            "dependencies": [match.to_report(graph) for match in traverse(graph, seeds, 1)],
            "dependents": [match.to_report(graph) for match in traverse(graph, seeds, 1, reverse=True)],
        }

    app.mount("/", StaticFiles(directory=frontend, html=True), name="workspace")
    return app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path, help="Local Git repository to compare")
    parser.add_argument("--port", type=int, default=8765, help="Loopback port (default 8765)")
    parser.add_argument("--frontend", type=Path, default=Path("frontend/dist"),
                        help="Directory containing the built web workspace")
    args = parser.parse_args()
    if not args.repository.is_dir():
        parser.error("the repository directory does not exist")
    if not (args.frontend / "index.html").is_file():
        parser.error("build the frontend with npm run build in frontend/ or set --frontend")
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    uvicorn.run(create_app(args.repository.absolute(), args.frontend.absolute()),
                host="127.0.0.1", port=args.port, proxy_headers=False)


if __name__ == "__main__":
    main()
