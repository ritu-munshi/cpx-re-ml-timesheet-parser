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

# from app.models.common.document import Document ,  Document


class TimesheetBatchDocument(Base):
    __tablename__ = "TimesheetBatchDocument"
    __table_args__ = {"schema": "Finance"}

    batch_doc_id = mapped_column("BatchDocID", Integer, primary_key=True, index=True)
    batch_id = mapped_column(
        "BatchID", Integer, ForeignKey("Finance.TimesheetBatch.BatchID")
    )
    project_id = mapped_column("ProjectID", Integer, nullable=True)
    document_id = mapped_column(
        "DocumentID", Integer, ForeignKey("Common.Document.DocumentID")
    )
    # document_id = mapped_column("DocumentID", Integer, nullable=False)
    start_date = mapped_column("StartDate", Date, default=datetime.now)
    # end_date = mapped_column("EndDate", Date, nullable=True)
    end_date = mapped_column("EndDate", Time, nullable=False, default=datetime.now)
    # status_id = mapped_column("StatusID", Integer, ForeignKey('Common.Status.StatusID'), nullable=False)
    status_id = mapped_column("StatusID", Integer, default=1358)
    # 1358 - Not started, 1359 - In Progress, 1360 - Completed, 1361 - Completed with Errors, 1362 - Cancelled
    # 1361 - Failed, 1363 - Email on hold
    completed_on = mapped_column("CompletedOn", DateTime, nullable=True)
    reason_notes = mapped_column("ReasonNotes", String(500), nullable=True)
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
    extracted_text = mapped_column(
        "ExtractedText", String(1000000), nullable=True
    )  # For storing extracted text from the document
    timesheet_no = mapped_column("TimesheetNo", Integer, nullable=True)

    batch = relationship("TimesheetBatch", back_populates="documents")
    document = relationship("Document", back_populates="batch_documents")
