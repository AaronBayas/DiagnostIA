"""Arranque local sin Docker: `python -m app.servidor [--reload]`.

En Windows, psycopg en modo asincrono no funciona con el ProactorEventLoop por defecto,
asi que se arranca uvicorn sobre un SelectorEventLoop. En Linux (contenedor) se usa uvicorn directamente.
"""

import argparse
import asyncio
import selectors

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.servidor")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    servidor = uvicorn.Server(
        uvicorn.Config("app.main:app", host=args.host, port=args.port, proxy_headers=True)
    )
    asyncio.run(servidor.serve(), loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()))


if __name__ == "__main__":
    main()
