from app.config.database import AsyncSessionLocal
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager

@asynccontextmanager
def get_db():
    async with AsyncSessionLocal() as session:
        yield session
