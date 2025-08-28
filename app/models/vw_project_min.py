from sqlalchemy import Integer, String
from sqlalchemy.orm import mapped_column
from app.models.base import Base

class VwProjectMin(Base):
    __tablename__ = "vw_project_min"
    project_id = mapped_column("ProjectID", Integer, primary_key=True)
    vms_ref = mapped_column("VMSRef", String)
    client_name = mapped_column("ClientName", String)
    first_name = mapped_column("FirstName", String)
    last_name = mapped_column("LastName", String)
    termination_date = mapped_column("TerminationDate", String)
    # Add other relevant fields
