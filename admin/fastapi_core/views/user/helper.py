# Path: fastapi_core/views/user/helper.py

# admin/fastapi_core/views/user/user_helper.py


from datetime import datetime, timedelta, timezone
from django.db import OperationalError, close_old_connections
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from channels.db import database_sync_to_async
from asgiref.sync import sync_to_async
from jose import jwt, JWTError, ExpiredSignatureError

from fastapi_core.conf.config import ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_MINUTES, ALGORITHM, SECRET_KEY
from applications.user.models import User, RefreshToken

token_auth_scheme = HTTPBearer(auto_error=False)


###############################################
# JWT CREATE TOKENS
###############################################
async def create_access_token(data: dict, expires_delta=None):
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    data.update({"exp": expire,"type":"access"})
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


def encode_refresh(user,sid,generation,expire):
    import uuid
    nonce=uuid.uuid4().hex
    data = dict(sub=user.username,exp=expire,type='refresh',sid=sid or 'legacy:'+user.username,guard_uid=str(user.pk),g=generation,jti=nonce)
    return jwt.encode(data,SECRET_KEY,algorithm=ALGORITHM)


async def create_refresh_token(user, sid=None, generation=0):
    expire = datetime.now(timezone.utc) + timedelta(minutes=REFRESH_TOKEN_EXPIRE_MINUTES)
    encoded = encode_refresh(user,sid,generation,expire)
    await async_save_refresh_token(user, encoded, expire)
    return encoded


###############################################
# DEPENDENCIES (STANDARD & SECURE)
###############################################

def get_user_by_username(username: str):
    """
    کاربر را با روابط پرمصرف select_related برمی‌گرداند تا
    user_serialize بدون کوئری اضافی کار کند.
    """
    close_old_connections()
    try:
        return (
            User.objects
            .select_related(
                'relation_profile',
                'relation_score',
                'relation_received_invitation__inviter',
            )
            .prefetch_related(
                'user_job_certificates',
            )
            .filter(username=username,is_active=True,deleted_at=None)
            .first()
        )
    except OperationalError:
        close_old_connections()
        return None


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(token_auth_scheme)):
    if not credentials:
        raise HTTPException(status_code=401, detail={"message": "احراز هویت لازم است"})
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub") if payload.get("type") == "access" else None
        if not username:
            raise HTTPException(status_code=400, detail={"message": "توکن معتبر نیست"})
    except ExpiredSignatureError:
        raise HTTPException(status_code=400, detail={"message": "توکن منقضی شده است"})
    except JWTError:
        raise HTTPException(status_code=400, detail={"message": "توکن معتبر نیست"})

    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=400, detail={"message": "حساب کاربری یافت نشد"})
    return user


def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(token_auth_scheme)):
    if not credentials:
        return None
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub") if payload.get("type") == "access" else None
        if not username:
            return None
    except (ExpiredSignatureError, JWTError):
        return None
    return get_user_by_username(username)


###############################################
# WS USER
###############################################
async def get_current_user_ws(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub") if payload.get("type") == "access" else None
        if not username:
            raise HTTPException(status_code=401, detail="توکن نامعتبر است")
        return await sync_to_async(User.objects.get)(username=username,is_active=True,deleted_at=None)
    except User.DoesNotExist:
        raise HTTPException(status_code=401, detail="کاربر یافت نشد")
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="توکن منقضی شده است")
    except JWTError:
        raise HTTPException(status_code=401, detail="توکن نامعتبر است")


###############################################
# DB Async
###############################################
@database_sync_to_async
def async_save_refresh_token(user, token, expire):
    from django.utils.crypto import salted_hmac
    RefreshToken.objects.create(user=user, token=salted_hmac("club.refresh",token,algorithm="sha256").hexdigest(), expires_at=expire)