from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.vw_project_min import VwProjectMin
from typing import List, Dict

class DataExtractionService:
    async def get_active_workers(self, db: AsyncSession) -> List[Dict]:
        stmt = select(VwProjectMin).where(
            (VwProjectMin.termination_date == None) |
            (VwProjectMin.termination_date > func.current_date())
        )
        result = await db.execute(stmt)
        return [row._asdict() for row in result.fetchall()]

    async def get_active_companies(self, db: AsyncSession) -> List[Dict]:
        stmt = select(
            VwProjectMin.client_name,
            func.count(VwProjectMin.project_id).label("project_count")
        ).group_by(VwProjectMin.client_name)
        result = await db.execute(stmt)
        return [dict(row) for row in result.fetchall()]
