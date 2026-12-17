import secrets
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from src.whosabi_search.config import settings
from src.whosabi_search.schemas import ProviderIn, SearchRequest, SearchResponse, SyncRequest

router = APIRouter(prefix="/v1", tags=["provider discovery"])

def require_api_key(x_api_key: str | None = Header(default=None)):
    if not settings.api_key:
        raise HTTPException(status_code=503, detail="API_KEY is not configured")
    if not x_api_key or not secrets.compare_digest(x_api_key, settings.api_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key")

@router.post("/search", response_model=SearchResponse, dependencies=[Depends(require_api_key)])
def search(payload: SearchRequest, request: Request):
    results = request.app.state.engine.search(payload.query, payload.filters, payload.top_k)
    return {"query": payload.query, "total": len(results), "results": results}

@router.post("/profiles/sync", dependencies=[Depends(require_api_key)])
def sync_profiles(payload: SyncRequest, request: Request):
    count = request.app.state.engine.sync(payload.providers)
    return {"status": "synced", "indexed_providers": count}

@router.post("/profiles/index", dependencies=[Depends(require_api_key)])
def index_profile(provider: ProviderIn, request: Request):
    count = request.app.state.engine.upsert(provider)
    return {"status": "indexed", "provider_id": provider.id, "indexed_providers": count}

@router.delete("/profiles/{provider_id}", dependencies=[Depends(require_api_key)])
def delete_profile(provider_id: str, request: Request):
    deleted = request.app.state.engine.delete(provider_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Provider not found in search index")
    return {"status": "deleted", "provider_id": provider_id}
