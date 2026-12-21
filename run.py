import sys, uvicorn
from backend.app.api import create

if __name__ == "__main__":
    uvicorn.run(
        create("--local" not in sys.argv),
        host="127.0.0.1",
        port=8765,
        access_log=False,
        proxy_headers=False,
    )
