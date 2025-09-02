"""
SQLAlchemy model for payroll timesheet transaction records.

This module defines the PayrollTimesheetTrans model, which stores payroll timesheet transaction entries.
"""
from sqlalchemy import Integer, Numeric, Date, Boolean, ForeignKey
from sqlalchemy.orm import mapped_column, relationship
from app.core.database import Base

class PayrollTimesheetTrans(Base):
    __tablename__ = "PayrollTimesheetTrans"
    __table_args__ = {"schema": "Payroll"}

    pay_time_trans_id = mapped_column("PayTimeTransID", Integer, primary_key=True)
    pay_time_id = mapped_column("PayTimeID", Integer, nullable=True)
    timesheet_detail_id = mapped_column(
        "TimesheetDetailID",
        Integer,
        ForeignKey('Finance.TimesheetDetail.TimesheetDetailID'),
        nullable=True
    )
    project_id = mapped_column("ProjectID", Integer, nullable=True)
    project_task_id = mapped_column("ProjectTaskID", Integer, nullable=True)
    ts_adjustment = mapped_column("TSAdjustment", Integer, nullable=True)
    timesheet_date = mapped_column("TimesheetDate", Date, nullable=True)
    hours_type_id = mapped_column("HoursTypeID", Integer, nullable=True)
    hours = mapped_column("Hours", Numeric(6, 2), nullable=True)
    rate = mapped_column("Rate", Numeric(19, 4), nullable=True)
    is_updated = mapped_column("IsUpdated", Boolean, nullable=True)
    is_ignore = mapped_column("IsIgnore", Boolean, nullable=True)

    timesheet_detail = relationship("TimesheetDetail", back_populates="payroll_trans")