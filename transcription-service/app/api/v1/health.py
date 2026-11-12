from fastapi import APIRouter

router = APIRouter(prefix="/api/v1", tags=["ops"])


@router.get("/health")
async def health() -> dict[str, str]:
    # Liveness only. Model readiness shows as 503 on submit, as the contract describes.
    return {"status": "ok"}
