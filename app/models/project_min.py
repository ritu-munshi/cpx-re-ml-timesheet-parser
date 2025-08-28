from sqlalchemy import Integer, String
from sqlalchemy.orm import mapped_column
from app.models.base import Base

class ProjectMin(Base):
    __tablename__ = "project_min"
    project_id = mapped_column("ProjectID", Integer, primary_key=True)
    client_name = mapped_column("ClientName", String)
    # Add other relevant fields
