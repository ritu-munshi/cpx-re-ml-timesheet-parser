"""
SQLAlchemy model for Payroll.Lookup_PayrollCode table.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Integer, String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class LookupPayrollCode(Base):
    """
    Model representing the Payroll.Lookup_PayrollCode table in SQL Server.
    """

    __tablename__ = "Lookup_PayrollCode"
    __table_args__ = {"schema": "Payroll"}

    # Mandatory fields
    payroll_code_id: Mapped[int] = mapped_column("PayrollCodeID", Integer, primary_key=True)
    country_id: Mapped[int] = mapped_column("CountryID", Integer, nullable=False)
    payroll_code: Mapped[str] = mapped_column("PayrollCode", String(25), nullable=False)
    paid_payroll: Mapped[bool] = mapped_column("PaidPayroll", Boolean, nullable=False)

    # Optional fields
    payroll_code_short: Mapped[Optional[str]] = mapped_column("PayrollCodeShort", String(25), nullable=True)
    payroll_frequency_id: Mapped[Optional[int]] = mapped_column("PayrollFrequencyID", Integer, nullable=True)
    employment_type_id: Mapped[Optional[int]] = mapped_column("EmploymentTypeID", Integer, nullable=True)
    is_for_timesheet: Mapped[Optional[bool]] = mapped_column("IsForTimesheet", Boolean, nullable=True)
    is_emp_editable: Mapped[Optional[bool]] = mapped_column("IsEmpEditable", Boolean, nullable=True)
    parent_payroll_code_id: Mapped[Optional[int]] = mapped_column("ParentPayrollCodeID", Integer, nullable=True)
    is_active: Mapped[Optional[bool]] = mapped_column("IsActive", Boolean, nullable=True)
    created_by: Mapped[Optional[int]] = mapped_column("CreatedBy", Integer, nullable=True)
    created_on: Mapped[Optional[datetime]] = mapped_column("CreatedOn", DateTime, nullable=True)
    created_from_ip: Mapped[Optional[str]] = mapped_column("CreatedFromIP", String(40), nullable=True)
    modified_by: Mapped[Optional[int]] = mapped_column("ModifiedBy", Integer, nullable=True)
    modified_on: Mapped[Optional[datetime]] = mapped_column("ModifiedOn", DateTime, nullable=True)
    modified_from_ip: Mapped[Optional[str]] = mapped_column("ModifiedFromIP", String(40), nullable=True)
    month_start_day: Mapped[Optional[int]] = mapped_column("MonthStartDay", Integer, nullable=True)
    month_end_day: Mapped[Optional[int]] = mapped_column("MonthEndDay", Integer, nullable=True)
    pay_day: Mapped[Optional[int]] = mapped_column("PayDay", Integer, nullable=True)
    def_income_account_id: Mapped[Optional[int]] = mapped_column("DefIncomeAccountID", Integer, nullable=True)
    def_expense_account_id: Mapped[Optional[int]] = mapped_column("DefExpenseAccountID", Integer, nullable=True)

    def __repr__(self) -> str:
        return f"<LookupPayrollCode(payroll_code_id={self.payroll_code_id}, payroll_code={self.payroll_code})>"