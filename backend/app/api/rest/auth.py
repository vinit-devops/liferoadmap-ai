from fastapi import APIRouter, Depends

from app.api.deps import current_user
from app.db.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/verify")
async def verify(user: User = Depends(current_user)) -> dict:
    return {
        "id": str(user.id),
        "firebase_uid": user.firebase_uid,
        "email": user.email,
        "phone": user.phone,
        "locale": user.locale,
    }
