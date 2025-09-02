"""
SQLAlchemy model for timesheet detail information.

This module defines the TimesheetDetail model, which stores detailed timesheet entries.
"""

from sqlalchemy import Integer, BigInteger, Date, Numeric, Time, Boolean, ForeignKey
from sqlalchemy.orm import mapped_column, relationship
from app.core.database import Base
from app.models.payroll.payroll_timesheet_trans import PayrollTimesheetTrans


class TimesheetDetail(Base):
    __tablename__ = "TimesheetDetail"
    __table_args__ = {"schema": "Finance"}

    timesheet_detail_id = mapped_column(
        "TimesheetDetailID", BigInteger, primary_key=True
    )
    timesheet_no = mapped_column(
        "TimesheetNo",
        Integer,
        ForeignKey("Finance.Timesheet.TimesheetNo"),
        nullable=True,
    )
    project_task_id = mapped_column("ProjectTaskID", Integer, nullable=True)
    timesheet_date = mapped_column("TimesheetDate", Date, nullable=True)
    hours_type_id = mapped_column("HoursTypeID", Integer, nullable=True)
    hours = mapped_column("Hours", Numeric(6, 2), nullable=True)
    do_not_bill = mapped_column("DoNotBill", Boolean, nullable=False, default=False)
    start_time = mapped_column("StartTime", Time, nullable=True)
    meal_time_start = mapped_column("MealTimeStart", Time, nullable=True)
    meal_time_end = mapped_column("MealTimeEnd", Time, nullable=True)
    end_time = mapped_column("EndTime", Time, nullable=True)

    timesheet = relationship("Timesheet", back_populates="details")
    payroll_trans = relationship(
        "PayrollTimesheetTrans", back_populates="timesheet_detail"
    )
