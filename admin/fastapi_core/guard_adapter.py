from jose import jwt, JWTError
from fastapi_core.conf.config import SECRET_KEY, ALGORITHM


def verified_claims(token):
    try:
        payload = jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        return payload if payload.get("type") in ("access","refresh") and payload.get("exp") else None
    except (JWTError,ValueError,TypeError,OverflowError):
        return None
