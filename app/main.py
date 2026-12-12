from fastapi import FastAPI

from app.routers.auth import router as auth_router
from app.routers.jobs import router as jobs_router

app = FastAPI(
    title="AutoResearch API",
    description="Multi-agent research automation platform",
    version="2.0.0",
)

app.include_router(jobs_router)
app.include_router(auth_router)


@app.get("/")
def root():
    return {
        "name": "AutoResearch",
        "version": "2.0.0",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
