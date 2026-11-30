from fastapi import APIRouter, Depends

from app.api.v1 import auth, classes, content, context, conversations, curriculum, generate, health, jobs, lectures, quiz, teacher
from app.deps import require_csrf

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_csrf)])
for module in (health, auth, classes, content, context, conversations, curriculum, generate, jobs, lectures, quiz, teacher):
    router.include_router(module.router)
