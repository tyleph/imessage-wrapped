"""One phone per running Mac. No credentials survive restart."""

import io, base64, secrets, time, threading
import qrcode
from fastapi import HTTPException, Request, Response


class Pair:
    def __init__(self, host):
        self.host = host
        self.guard = threading.RLock()
        self.clear()

    def clear(self):
        self.ticket = self.token = self.code = None
        self.expires = 0
        self.state = "idle"

    def valid(self, req, touch=False):
        with self.guard:
            if time.monotonic() >= self.expires:
                self.clear()
            if not self.token or self.token != req.cookies.get("__Host-wrapped"):
                return False
            if touch and self.state == "connected":
                self.expires = time.monotonic() + 900
            return self.state == "connected"

    def routes(self, app, phone):
        if phone:

            @app.post("/api/claim")
            async def claim(req: Request, res: Response):
                ticket = (await req.body()).decode("ascii", errors="ignore")
                with self.guard:
                    self.valid(req)
                    if not self.ticket or self.ticket != ticket:
                        raise HTTPException(403)
                    self.ticket = None
                    self.token = secrets.token_urlsafe()
                    self.code = str(secrets.randbelow(900000) + 100000)
                    self.state = "waiting"
                    res.set_cookie(
                        "__Host-wrapped",
                        self.token,
                        secure=True,
                        httponly=True,
                        samesite="strict",
                    )
                    return self.code

            @app.get("/api/status")
            def status(req: Request):
                with self.guard:
                    if self.valid(req):
                        return "connected"
                    if self.token and self.token == req.cookies.get("__Host-wrapped"):
                        return "waiting"
                    return "idle"

        else:

            @app.post("/api/invite")
            def invite():
                with self.guard:
                    self.clear()
                    self.ticket = secrets.token_urlsafe()
                    self.state = "invited"
                    self.expires = time.monotonic() + 120
                    buf = io.BytesIO()
                    qrcode.make(f"https://{self.host}/#{self.ticket}").save(
                        buf, format="PNG"
                    )
                    return (
                        "data:image/png;base64,"
                        + base64.b64encode(buf.getvalue()).decode()
                    )

            @app.get("/api/status")
            def status_mac(req: Request):
                with self.guard:
                    self.valid(req)
                    return dict(
                        state=self.state,
                        code=self.code if self.state == "waiting" else None,
                    )

            @app.post("/api/approve")
            async def approve(req: Request):
                code = await req.body()
                with self.guard:
                    self.valid(req)
                    if self.state != "waiting" or code != self.code.encode():
                        raise HTTPException(403)
                    self.state = "connected"
                    self.expires = time.monotonic() + 900
                    return True

        @app.post("/api/disconnect")
        def disconnect(req: Request):
            with self.guard:
                if phone and not self.valid(req):
                    raise HTTPException(403)
                self.clear()
                return True
