#!/usr/bin/env python3
"""Create the default development admin user if none exist."""

import asyncio

from app.db import models  # noqa: F401
from app.db.seed import seed_default_admin
from app.db.session import AsyncSessionLocal


async def main() -> None:
    async with AsyncSessionLocal() as session:
        await seed_default_admin(session)
    print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(main())
