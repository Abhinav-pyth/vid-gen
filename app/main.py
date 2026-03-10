from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.routes.projects import router as projects_router
from app.routes.progress import router as progress_router
from app.services.health import router as health_router

app = FastAPI(title=settings.app_name, debug=settings.debug)

BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/workspace", StaticFiles(directory=settings.workspace_dir), name="workspace")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app.include_router(health_router, prefix="/api")
app.include_router(projects_router, prefix="/api")
app.include_router(progress_router, prefix="/api")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main input form."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/status/{project_id}", response_class=HTMLResponse)
async def status_page(request: Request, project_id: str):
    """Serve the project status page."""
    return templates.TemplateResponse(
        "status.html", {"request": request, "project_id": project_id}
    )


@app.get("/preview/{project_id}", response_class=HTMLResponse)
async def preview_page(request: Request, project_id: str):
    """Serve the scene preview and edit page."""
    return templates.TemplateResponse(
        "preview.html", {"request": request, "project_id": project_id}
    )
