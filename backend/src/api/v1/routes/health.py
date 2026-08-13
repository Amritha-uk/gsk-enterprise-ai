from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def liveness() -> dict:
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness() -> dict:
    # Container Apps readiness probe — kept dependency-free so a slow
    # downstream (Cosmos, OpenAI) doesn't flap the pod out of rotation;
    # deep dependency checks are exposed separately via /health/dependencies.
    return {"status": "ready"}
