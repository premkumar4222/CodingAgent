import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router as api_router
from app.database.db_service import init_db
from app.config.config import settings

# Setup logger format
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Enterprise Data Engineering Transformation Assistant API",
    description="Multi-agent clinical study metadata pipeline translation engine using LangGraph, Qdrant, Neo4j, RDFLib, and MCP.",
    version="1.0.0"
)

# Enable standard CORS permissions
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles

# Register routes
app.include_router(api_router, prefix="/api")

# Mount Static Front-end UI Dashboard
app.mount("/", StaticFiles(directory="app/static", html=True), name="static")

@app.on_event("startup")
async def on_startup():
    logger.info("Starting Enterprise Data Transformation Assistant application...")
    # Initialize SQLite schema
    init_db()

@app.get("/health")
def health_check():
    return {
        "status": "HEALTHY",
        "llm_provider": settings.DEFAULT_LLM_PROVIDER,
        "database": "CONNECTED",
        "qdrant": "CONNECTED"
    }

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
