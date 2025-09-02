"""
SQLAlchemy model for timesheet information.

This module defines the Timesheet model, which stores employee timesheet records.
"""

from sqlalchemy import Integer, String, DateTime, Boolean, Date, ForeignKey
from sqlalchemy.orm import mapped_column, relationship
from app.core.database import Base
from app.models.finance.timesheet_detail import TimesheetDetail
from app.models.finance.timesheet_document import TimesheetDocument
from app.models.finance.timesheet_perdiem import TimesheetPerdiem


class Timesheet(Base):
    """
    SQLAlchemy model for the Finance.Timesheet database table.

    This model represents timesheet records with project, date, and status information.
    """

    __tablename__ = "Timesheet"
    __table_args__ = {"schema": "Finance"}

    timesheet_no = mapped_column("TimesheetNo", Integer, primary_key=True)
    project_id = mapped_column("ProjectID", Integer)
    start_date = mapped_column("StartDate", Date)
    end_date = mapped_column("EndDate", Date)
    do_not_bill = mapped_column("DoNotBill", Boolean)
    document_id = mapped_column(
        "DocumentID", Integer, ForeignKey("Common.Document.DocumentID"), nullable=True
    )
    timesheet_template_id = mapped_column("TimesheetTemplateID", Integer)
    timesheet_frequency_id = mapped_column("TimesheetFrequencyID", Integer)
    is_updated = mapped_column("IsUpdated", Boolean)
    created_by = mapped_column("CreatedBy", Integer)
    created_on = mapped_column("CreatedOn", DateTime)
    created_from_ip = mapped_column("CreatedFromIP", String(40))
    modified_by = mapped_column("ModifiedBy", Integer)
    modified_on = mapped_column("ModifiedOn", DateTime)
    modified_from_ip = mapped_column("ModifiedFromIP", String(40))
    reference_id = mapped_column("ReferenceID", String(50))
    site_project_id = mapped_column("SiteProjectID", Integer)
    site_employee_id = mapped_column("SiteEmployeeID", Integer)
    batch_id = mapped_column("BatchID", Integer)
    is_approved = mapped_column("IsApproved", Boolean)
    timesheet_note = mapped_column("TimesheetNote", String(250))
    change_reason_id = mapped_column("ChangeReasonID", Integer)
    timesheet_status_id = mapped_column("TimesheetStatusID", Integer)

    details = relationship(
        "TimesheetDetail", back_populates="timesheet", cascade="all, delete-orphan"
    )
    documents = relationship("TimesheetDocument", back_populates="timesheet")
    # perdiem_entries = relationship("TimesheetPerdiem", back_populates="timesheet")
