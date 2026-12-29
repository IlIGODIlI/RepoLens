import argparse
import uvicorn
from pathlib import Path
from urllib.parse import urlsplit
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from repolens.config import config
from repolens.api.routes import router as api_router
from repolens.core.repository import RepositoryManager


app = FastAPI(
    title="RepoLens",
    description="AI-powered repository intelligence engine & graph reasoning layer",
    version="0.1.0",
)

# Names this server answers to. --host adds to them.
LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]", config.HOST}


@app.middleware("http")
async def only_this_computer(request: Request, call_next):
    """The API can read any folder, so other websites open in the browser must not reach it.

    Checking the Host header stops DNS rebinding. Checking Origin stops ordinary cross-site requests.
    """
    host = request.headers.get("host", "")
    if urlsplit(f"//{host}").hostname not in {name.strip("[]") for name in LOCAL_HOSTS}:
        return JSONResponse({"detail": "Unknown host"}, status_code=400)
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).netloc != host:
        return JSONResponse({"detail": "Requests from other websites are refused"}, status_code=403)
    return await call_next(request)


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

    LOCAL_HOSTS.add(args.host)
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
