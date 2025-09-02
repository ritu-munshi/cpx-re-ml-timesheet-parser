from sqlalchemy import Column, Integer, String, DateTime
from app.core.database import Base

class ProjectTask(Base):
    __tablename__ = "ProjectTask"
    __table_args__ = {"schema": "Finance"}  # Replace with actual schema if not "dbo"

    ProjectTaskID = Column(Integer, primary_key=True)
    ProjectID = Column(Integer, nullable=True)
    TaskDescription = Column(String(255), nullable=True)
    CreatedBy = Column(Integer, nullable=True)
    CreatedOn = Column(DateTime, nullable=True)
    CreatedFromIP = Column(String(40), nullable=True)
    ModifiedBy = Column(Integer, nullable=True)
    ModifiedOn = Column(DateTime, nullable=True)
    ModifiedFromIP = Column(String(40), nullable=True)