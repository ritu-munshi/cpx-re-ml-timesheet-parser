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
        return [dict(row._mapping) for row in result.fetchall()]

    async def get_active_companies(self, db: AsyncSession) -> List[Dict]:
        # Get both client names and worker names from active projects
        stmt = select(
            VwProjectMin.client_name,
            VwProjectMin.first_name,
            VwProjectMin.last_name,
            VwProjectMin.vms_ref,
            VwProjectMin.project_id
        ).where(
            (VwProjectMin.termination_date == None) |
            (VwProjectMin.termination_date > func.current_date())
        )
        result = await db.execute(stmt)
        return [dict(row._mapping) for row in result.fetchall()]

    async def get_training_data_summary(self, db: AsyncSession) -> Dict:
        """Get a summary of unique client names and worker names for ML training"""
        stmt = select(
            VwProjectMin.client_name,
            VwProjectMin.first_name,
            VwProjectMin.last_name
        ).where(
            (VwProjectMin.termination_date == None) |
            (VwProjectMin.termination_date > func.current_date())
        ).distinct()
        result = await db.execute(stmt)
        
        rows = result.fetchall()
        client_names = set()
        worker_names = set()
        
        for row in rows:
            row_dict = dict(row._mapping)
            if row_dict['client_name']:
                client_names.add(row_dict['client_name'])
            if row_dict['first_name'] and row_dict['last_name']:
                full_name = f"{row_dict['first_name']} {row_dict['last_name']}"
                worker_names.add(full_name)
        
        return {
            "client_names": sorted(list(client_names)),
            "worker_names": sorted(list(worker_names)),
            "client_count": len(client_names),
            "worker_count": len(worker_names)
        }
