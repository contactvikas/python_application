import os
import httpx
from fastapi import Header, HTTPException, Depends

AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL", "http://localhost:8001")


# Idi "service-to-service call" example - product-service tokenu decode cheyadu,
# instead auth-service ni call chesi "idi valid userena?" ani adugutundi.
def get_current_user(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")

    try:
        resp = httpx.get(
            f"{AUTH_SERVICE_URL}/verify-token",
            headers={"Authorization": authorization},
            timeout=5.0,
        )
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Auth service unavailable")

    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return resp.json()


def require_admin(user: dict = Depends(get_current_user)):
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
