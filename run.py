import argparse
import uvicorn
from backend.app.api import create

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true", help="Use Messages on this Mac")
    args = parser.parse_args()
    uvicorn.run(
        create(demo=not args.local),
        host="127.0.0.1",
        port=8765,
        access_log=False,
        proxy_headers=False,
    )
