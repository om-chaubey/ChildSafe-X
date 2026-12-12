"""ChildSafe-X FastAPI application entry point."""
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.api.routes import router
from app.api.datasets import router as dataset_router
from app.api.privacy_review import router as privacy_review_router
from app.api.school import router as school_router
from app.api.privacy_preview import router as preview_router
from app.api.policy_compare import router as comparison_router
from app.api.textbook import router as textbook_router
from app.api.teacher_lessons import router as teacher_lessons_router
from app.api.evaluation import router as evaluation_router
from app.services import school_store
from starlette.middleware.trustedhost import TrustedHostMiddleware


@asynccontextmanager
async def lifespan(app):
    school_store.initialize()
    yield

app = FastAPI(
    title="ChildSafe-X",
    description="A prototype adaptive, privacy-aware safety gateway for AI used by minors.",
    version="1.3.0",
    lifespan=lifespan,
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1','localhost','testserver'])
app.include_router(school_router, prefix='/api/v1/school', tags=['school workspace'])
app.include_router(preview_router, prefix='/api/v1/school', tags=['student privacy preview'])
app.include_router(comparison_router, prefix='/api/v1/school', tags=['teacher comparison'])
app.include_router(textbook_router, prefix='/api/v1/school', tags=['textbook mode'])
app.include_router(teacher_lessons_router, prefix='/api/v1/school', tags=['teacher lessons'])
app.include_router(evaluation_router, prefix='/api/v1/evaluation', tags=['evaluation'])
app.include_router(router, prefix="/api/v1", tags=["safety"])
app.include_router(dataset_router, prefix="/api/v1/dataset", tags=["dataset"])
app.include_router(privacy_review_router, prefix="/api/v1/privacy-review", tags=["privacy review"])
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
@app.get("/school", include_in_schema=False)
def root() -> FileResponse:
    return FileResponse(STATIC_DIR / "school.html")


@app.get("/lab", include_in_schema=False)
def lab_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/dataset", include_in_schema=False)
def dataset_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "dataset.html")


@app.get("/challenge", include_in_schema=False)
def challenge_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "challenge.html")


@app.get("/privacy-review", include_in_schema=False)
def privacy_review_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "privacy-review.html")


@app.get('/evaluation', include_in_schema=False)
def evaluation_page() -> FileResponse:
    return FileResponse(STATIC_DIR/'evaluation.html')
