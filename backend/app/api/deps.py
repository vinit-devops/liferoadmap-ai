from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.db.session import get_db_session
from app.services.auth.firebase import verify_id_token


async def current_user(
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    decoded = verify_id_token(token)
    firebase_uid = decoded["uid"]

    user = await session.scalar(select(User).where(User.firebase_uid == firebase_uid))
    if user is None:
        user = User(
            firebase_uid=firebase_uid,
            email=decoded.get("email"),
            phone=decoded.get("phone_number"),
            locale=decoded.get("locale"),
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user
