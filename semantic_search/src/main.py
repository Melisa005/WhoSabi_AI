from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.whosabi_search.config import settings
from src.whosabi_search.engine import SearchEngine
from src.whosabi_search.api import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = SearchEngine()
    yield
    app.state.engine = None

app = FastAPI(
    title="WhoSabi Provider Discovery API",
    description="Hybrid semantic and lexical provider search for WhoSabi.",
    version="1.0.0",
    lifespan=lifespan,
)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-API-Key"],
    )

@app.get("/health", tags=["operations"])
def health():
    return {"status": "healthy", "service": "whosabi-provider-discovery"}

@app.get("/ready", tags=["operations"])
def ready():
    engine = getattr(app.state, "engine", None)
    return {"status": "ready" if engine else "starting",
            "indexed_providers": engine.count if engine else 0}

app.include_router(router)
