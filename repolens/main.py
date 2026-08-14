import argparse
import os
import sys
import uvicorn
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from repolens.config import config
from repolens.api.routes import router as api_router
from repolens.core.repository import RepositoryManager


app = FastAPI(
    title="RepoLens",
    description="AI-powered repository intelligence engine & graph reasoning layer",
    version="0.1.0",
)

# Mount API router
app.include_router(api_router)

# Static directory path
STATIC_DIR = Path(__file__).parent.parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def read_root():
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "RepoLens API is running. Visit /docs for OpenAPI documentation."}


def main():
    parser = argparse.ArgumentParser(description="RepoLens Repository Intelligence Engine")
    parser.add_argument("--repo", type=str, default=".", help="Target repository directory path")
    parser.add_argument("--scan", action="store_true", help="Perform immediate repository scan & graph build")
    parser.add_argument("--port", type=int, default=config.PORT, help="Server port")
    parser.add_argument("--host", type=str, default=config.HOST, help="Server host")
    args = parser.parse_args()

    target_path = Path(args.repo).resolve()
    print(f"🔍 Initializing RepoLens on: {target_path}")

    manager = RepositoryManager(str(target_path))
    has_git, msg = manager.initialize_git_if_needed()
    print(f"📌 Git Status: {msg}")

    if args.scan:
        print("⚡ Running repository scan & graph construction...")
        scan_res = manager.scan_and_ingest()
        print(f"✅ Ingestion complete: {scan_res['files_scanned']} files scanned, {scan_res['files_analyzed']} analyzed.")
        print(f"📊 Graph Nodes: {scan_res['graph_summary']['total_nodes']}, Edges: {scan_res['graph_summary']['total_edges']}")

    print(f"🚀 Starting RepoLens Web Server at http://{args.host}:{args.port}")
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
