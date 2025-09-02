"""
SQLAlchemy model for timesheet per diem records.

This module defines the TimesheetPerDiem model, which stores per diem entries for timesheets.
"""

from sqlalchemy import Integer, String, DateTime, Date, Numeric
from sqlalchemy.orm import mapped_column
from app.core.database import Base


class TimesheetPerdiem(Base):
    """
    SQLAlchemy model for the Finance.TimesheetPerDiem table.
    Stores per diem entries for timesheets.
    """

    __tablename__ = "TimesheetPerDiem"
    __table_args__ = {"schema": "Finance"}

    timesheet_perdiem_id = mapped_column(
        "TimesheetPerdiemID", Integer, primary_key=True, nullable=False
    )
    timesheet_no = mapped_column("TimesheetNo", Integer, nullable=False)
    timesheet_date = mapped_column("TimesheetDate", Date, nullable=False)
    perdiem_type_id = mapped_column("PerdiemTypeID", Integer, nullable=False)
    perdiem_amount = mapped_column("PerdiemAmount", Numeric(19, 4), nullable=False)
    created_by = mapped_column("CreatedBy", Integer, nullable=True)
    created_on = mapped_column("CreatedOn", DateTime, nullable=True)
    created_from_ip = mapped_column("CreatedFromIP", String(40), nullable=True)
    modified_by = mapped_column("ModifiedBy", Integer, nullable=True)
    modified_on = mapped_column("ModifiedOn", DateTime, nullable=True)
    modified_from_ip = mapped_column("ModifiedFromIP", String(40), nullable=True)
