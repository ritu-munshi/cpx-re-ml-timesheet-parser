"""
TimesheetBatch model for managing payroll timesheet batches in the Finance schema.
This model includes fields for batch ID, status, creation details, and relationships to associated documents.
"""

from datetime import datetime
from sqlalchemy import (
    DateTime,
    Integer,
    BigInteger,
    Date,
    Numeric,
    String,
    Time,
    Boolean,
    ForeignKey,
)
from sqlalchemy.orm import mapped_column, relationship
from app.core.database import Base
from app.models.payroll.payroll_timesheet_trans import PayrollTimesheetTrans


class TimesheetBatch(Base):
    __tablename__ = "TimesheetBatch"
    __table_args__ = {"schema": "Finance"}

    batch_id = mapped_column("BatchID", Integer, primary_key=True, autoincrement=True)
    batch_name = mapped_column("BatchName", String(150), nullable=False)
    status_id = mapped_column("StatusID", Integer, default=0)
    created_by = mapped_column("CreatedBy", Integer, nullable=True)
    created_on = mapped_column(
        "CreatedOn", DateTime, default=datetime.now, nullable=True
    )
    created_from_ip = mapped_column("CreatedfromIP", String(50), nullable=True)
    modified_by = mapped_column("ModifiedBy", Integer, nullable=True)
    modified_on = mapped_column(
        "ModifiedOn", DateTime, default=datetime.now, nullable=True
    )
    modified_from_ip = mapped_column("ModifiedfromIP", String(50), nullable=True)

    documents = relationship("TimesheetBatchDocument", back_populates="batch")
