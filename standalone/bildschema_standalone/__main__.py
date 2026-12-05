"""python3 -m bildschema_standalone serve|adduser|setup --data DIR"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import logging
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(prog="bildschema")
    ap.add_argument("command", choices=["serve", "adduser", "users", "setup"])
    ap.add_argument("--data", default="/var/lib/bildschema", help="data folder")
    ap.add_argument("--language", choices=["sv", "en"], help="setup: the language, if none is set yet")
    ap.add_argument("--admin", action="store_true", help="adduser: as administrator")
    args = ap.parse_args()
    data = Path(args.data)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    if args.command == "serve":
        from .app import async_serve  # noqa: PLC0415

        asyncio.run(async_serve(data))
        return 0
    return asyncio.run(_tool(args, data))


async def _tool(args, data: Path) -> int:
    from bildschema_core.errors import BildschemaError  # noqa: PLC0415
    from bildschema_core.users import Users  # noqa: PLC0415

    from . import system  # noqa: PLC0415
    from .platform import StandalonePlatform  # noqa: PLC0415
    from .store import async_flush_all  # noqa: PLC0415

    p = StandalonePlatform(data)
    if args.command == "setup":
        store = p.store(system.STORE_KEY)
        if not (await store.async_load() or {}).get("language"):
            await store.async_save({"language": args.language or system.default_language()})
        return 0
    await system.async_load(p)
    users = Users(p)
    await users.async_load()
    if args.command == "users":
        print(len(users.export()))
        return 0
    # adduser: user name and password on standard input (two lines), or asked for here.
    if sys.stdin.isatty():
        username = input("Användarnamn: " if p.language == "sv" else "User name: ").strip()
        password = getpass.getpass("Lösenord: " if p.language == "sv" else "Password: ")
    else:
        lines = sys.stdin.read().split("\n")
        username, password = (lines + ["", ""])[0].strip(), (lines + ["", ""])[1]
    try:
        await users.async_save_user({"name": username, "username": username, "password": password, "role": "admin" if args.admin else "user"})
    except BildschemaError as err:
        print(err, file=sys.stderr)
        return 1
    await async_flush_all()
    return 0


if __name__ == "__main__":
    sys.exit(main())
