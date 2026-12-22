import json, os, sqlite3, threading, tempfile
from pathlib import Path
from datetime import date
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from .models import build
from .importers import DB, readonly, load, body_text
from fixtures.demo import sample

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "private"
lock = threading.Lock()


def snapshot(year, demo):
    if not 2007 <= year <= date.today().year:
        raise HTTPException(400, "Choose a valid year.")
    return PRIVATE / f'{"demo" if demo else "local"}-{year}.json'


def refresh(year, demo):
    path = snapshot(year, demo)
    if not lock.acquire(False):
        raise HTTPException(409, "Refresh in progress. Try again shortly.")
    try:
        result = build(year, sample(year) if demo else load(year))
        path.parent.mkdir(mode=0o700, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w", dir=path.parent, delete=False
        ) as out:
            json.dump(result, out, allow_nan=False)
        os.replace(out.name, path)
        return result["data"]
    except (OSError, sqlite3.Error):
        raise HTTPException(
            503,
            "Check Messages sync, Full Disk Access and free disk space, then retry.",
        )
    except ValueError:
        raise HTTPException(404, "No iMessages found for this year. Try another year.")
    finally:
        lock.release()


def read(year, demo):
    path = snapshot(year, demo)
    if not path.exists():
        return None
    return json.loads(path.read_text())


def message_texts(year, demo, ids):
    if not ids:
        return {}
    if demo:
        wanted = set(ids)
        return {m.guid: m.text for m in sample(year)[2] if m.guid in wanted}
    texts = {}
    try:
        db = readonly(DB)
        try:
            for start in range(0, len(ids), 500):
                batch = ids[start : start + 500]
                for guid, plain, blob in db.execute(
                    "select guid,text,attributedBody from message where guid in ("
                    + ",".join("?" for _ in batch)
                    + ")",
                    batch,
                ):
                    texts[guid] = (
                        (plain or body_text(blob) or "").replace("\ufffc", "").strip()
                    )
        finally:
            db.close()
    except sqlite3.Error:
        raise HTTPException(503, "Check Messages access and try again.") from None
    return texts


def replay(year, demo, sid, key, phone=False):
    snap = read(year, demo)
    if not snap or snap["data"]["id"] != sid:
        raise HTTPException(409, "Snapshot changed. Reload the recap.")
    refs = snap["refs"].get(key)
    if not phone and key.startswith("ai-"):
        from .fireworks import current

        book = current(PRIVATE, year, demo, sid, snap["data"]["friends"]) or {}
        for slot, story in book.get("friendships", {}).items():
            for kind, source in story.get("sources", {}).items():
                if key != f"ai-{slot}-{kind}":
                    continue
                window, focus = divmod(source["line"], 200)
                rows = snap["samples"][int(slot)][window]["rows"]
                name = snap["data"]["friends"][int(slot)]["name"]
                refs = [
                    [guid, "You" if mine else name, stamp, mine]
                    for guid, stamp, mine, _ in rows[max(0, focus - 4) : focus + 5]
                ]
    if not refs:
        raise HTTPException(404, "Unknown moment.")
    texts = message_texts(year, demo, [x[0] for x in refs])
    return [
        dict(
            who=name,
            time=t,
            mine=mine,
            text=texts.get(guid, "[Message unavailable]")
            or "[Media or unavailable text]",
        )
        for guid, name, t, mine in refs
    ]


def create(demo=True, phone=False, pair=None):
    if phone and not pair:
        raise ValueError("Pairing required")
    app = FastAPI(openapi_url=None)

    @app.middleware("http")
    async def protect(req: Request, call_next):
        from fastapi.responses import Response

        host = req.headers.get("host")
        if (
            host not in (pair.host,)
            if phone
            else host not in ("127.0.0.1:8765", "localhost:8765")
        ):
            return Response(status_code=403)
        if req.url.path.startswith("/api/") and (
            req.headers.get("x-wrapped") != "1"
            or req.headers.get("sec-fetch-site", "same-origin") != "same-origin"
            or req.headers.get("origin", str(req.base_url).rstrip("/"))
            != str(req.base_url).rstrip("/")
        ):
            return Response(status_code=403)
        if (
            phone
            and req.scope["path"].startswith("/api/")
            and req.scope["path"] not in ("/api/status", "/api/claim")
            and not pair.valid(req, True)
        ):
            return Response(status_code=403)
        if (
            phone
            and req.method != "GET"
            and req.scope["path"] not in ("/api/claim", "/api/disconnect")
        ):
            return Response(status_code=405)
        res = await call_next(req)
        res.headers["Cache-Control"] = "no-store"
        res.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'"
        )
        res.headers["Referrer-Policy"] = "no-referrer"
        return res

    if pair:
        pair.routes(app, phone)

    @app.get("/api/years/{year}")
    def get(year: int):
        s = read(year, demo)
        if demo and not phone and (
            not s or s.get("version") != 6 or "vocabulary" not in s["data"]
        ):
            refresh(year, True)
            s = read(year, True)
        if s and not phone:
            s["data"]["yearbook"] = fireworks.current(
                PRIVATE, year, demo, s["data"]["id"], s["data"]["friends"]
            )
        return dict(
            data=s["data"] if s else None, demo=demo, phone=phone, pairing=bool(pair)
        )

    if not phone:

        from . import fireworks

        fireworks.install(app, demo, lambda: PRIVATE, read, lock, message_texts)

        @app.post("/api/years/{year}/refresh")
        def update(year: int):
            return refresh(year, demo)

        @app.delete("/api/years/{year}")
        def delete(year: int):
            with fireworks.budget_lock, lock:
                snapshot(year, demo).unlink(missing_ok=True)
                ai = PRIVATE / f'ai-{"demo" if demo else "local"}-{year}.json'
                if ai.exists():
                    fireworks.save(ai, dict(spent=json.loads(ai.read_text())["spent"]))
            return True

    @app.get("/api/years/{year}/{sid}/replays/{key}")
    def messages(year: int, sid: str, key: str):
        return replay(year, demo, sid, key, phone)

    app.mount(
        "/", StaticFiles(directory=ROOT / "frontend/dist", html=True, check_dir=False)
    )
    return app
