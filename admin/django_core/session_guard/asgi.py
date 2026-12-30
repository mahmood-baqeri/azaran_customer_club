from channels.db import database_sync_to_async
from starlette.requests import HTTPConnection
from starlette.responses import JSONResponse
from .engine import Guard, address, fingerprint
from .middleware import DENIED
from .accounts import invalid, resolve_subject


class ApiGate:
    """Install as the outermost Starlette middleware. decode returns verified claims or None."""
    def __init__(self, app, decode, refresh_cookie="refresh_token", login_paths=(), logout_path=None):
        self.app, self.decode = app, decode
        self.cookie, self.login_paths, self.logout_path = refresh_cookie, login_paths, logout_path

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http","websocket"):
            return await self.app(scope,receive,send)
        conn = HTTPConnection(scope)
        headers = conn.headers
        guard = Guard(address(conn.client.host if conn.client else "127.0.0.1",
                              headers.get("x-forwarded-for","")), headers.get("user-agent",""))
        async def reject():
            if scope["type"] == "websocket":
                await send({"type":"websocket.close","code":4403})
            else:
                response = JSONResponse(DENIED,status_code=403,headers={"Cache-Control":"no-store"})
                if conn.cookies.get(self.cookie):
                    response.delete_cookie(self.cookie,path="/")
                await response(scope,receive,send)
        @database_sync_to_async
        def begin():
            if guard.blocked():
                return False
            auth = headers.get("authorization","").split(None,1)
            access = auth[1] if len(auth)==2 and auth[0].lower()=="bearer" else None
            identities = {}
            for token in (access,conn.cookies.get(self.cookie)):
                claims = self.decode(token) if token else None
                if claims and claims.get("sub"):
                    raw = claims.get("sid") or "legacy:"+str(claims["sub"])
                    uid = claims.get("guard_uid") or resolve_subject(claims["sub"])
                    if uid is None or invalid(uid,claims.get("g",0)):
                        return False
                    identities[fingerprint("api",raw)] = str(uid)
                    if token == access and claims.get("type")=="access":
                        conn.state.guard_verified = True
            if identities and guard.blocked(list(identities)):
                return False
            if identities:
                from .models import Visit
                if Visit.objects.filter(key__in=identities,ended__isnull=False).exists():
                    return False
            guard.count()
            if identities:
                key = next(iter(identities))
                guard.touch("API",key,identities[key])
            return True

        if not await begin():
            return await reject()
        path = scope["path"]
        async def wrapped(message):
            if message["type"] == "http.response.start":
                status = message["status"]
                issued = getattr(conn.state,"guard_issued",None)
                if issued and status < 400:
                    sid, account = issued
                    await database_sync_to_async(guard.touch)("API",fingerprint("api",sid),str(account))
                failed = scope["method"]=="POST" and path.endswith(self.login_paths) and 400<=status<500
                logout = self.logout_path and path.endswith(self.logout_path) and status<400 and scope["method"]=="POST"
                if failed or logout or status==403:
                    await database_sync_to_async(guard.finish)(status,failed,logout)
            await send(message)
        await self.app(scope,receive,wrapped)
