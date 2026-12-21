import argparse, ipaddress, threading, uvicorn
from backend.app.api import create, PRIVATE
from backend.app.pairing import Pair

if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--local", action="store_true")
    args.add_argument("--phone-ip")
    args.add_argument("--hostname")
    a = args.parse_args()
    opts = dict(access_log=False, proxy_headers=False)
    pair = None
    if a.phone_ip:
        ip = ipaddress.IPv4Address(a.phone_ip)
        if not any(
            ip in ipaddress.ip_network(n)
            for n in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")
        ):
            args.error("Use a private Wi-Fi address")
        pair = Pair((a.hostname or str(ip)) + ":8766")
        cert, key = PRIVATE / "phone.crt", PRIVATE / "phone.key"
        if not cert.exists() or not key.exists():
            args.error("Trusted certificate and private key required. See README.")
        thread = threading.Thread(
            target=uvicorn.run,
            args=(create(not a.local, True, pair),),
            kwargs=dict(
                host=str(ip),
                port=8766,
                ssl_certfile=str(cert),
                ssl_keyfile=str(key),
                **opts
            ),
            daemon=True,
        )
        thread.start()
    uvicorn.run(create(not a.local, pair=pair), host="127.0.0.1", port=8765, **opts)
