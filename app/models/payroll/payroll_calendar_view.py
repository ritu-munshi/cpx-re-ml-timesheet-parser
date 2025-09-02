"""
SQLAlchemy model for vw_PayrollCalendar view.
"""

from datetime import date
from typing import Optional
from sqlalchemy import Integer, String, Date
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class PayrollCalendarView(Base):
    """
    Model representing the vw_PayrollCalendar view in SQL Server.
    """

    __tablename__ = "vw_PayrollCalendar"

    # Mandatory fields
    calendar_id: Mapped[int] = mapped_column("CalendarID", Integer, primary_key=True)
    payroll_year: Mapped[int] = mapped_column("PayrollYear", Integer, nullable=False)
    payroll_code_id: Mapped[int] = mapped_column("PayrollCodeID", Integer, nullable=False)
    pay_date: Mapped[date] = mapped_column("PayDate", Date, nullable=False)
    start_date: Mapped[date] = mapped_column("StartDate", Date, nullable=False)
    end_date: Mapped[date] = mapped_column("EndDate", Date, nullable=False)
    payroll_code: Mapped[str] = mapped_column("PayrollCode", String, nullable=False)
    pay_date_period: Mapped[str] = mapped_column("PayDatePeriod", String, nullable=False)
    pay_period: Mapped[str] = mapped_column("PayPeriod", String, nullable=False)

    def __repr__(self) -> str:
        return f"<PayrollCalendarView(calendar_id={self.calendar_id}, pay_date={self.pay_date})>"