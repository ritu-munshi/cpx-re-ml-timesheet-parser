from datetime import datetime
from xmlrpc.client import DateTime
from sqlalchemy import Column, Integer, BigInteger, Date, Numeric, Time, Boolean
from app.core.database import Base
from sqlalchemy import (
    DECIMAL,
    Column,
    Float,
    Integer,
    String,
    DateTime,
    Date,
    Boolean,
    ForeignKey,
    Numeric,
    Time,
)
from sqlalchemy.orm import relationship
from app.models.common.document import Document


class TimesheetDocument(Base):
    __tablename__ = "TimesheetDocument"
    __table_args__ = {"schema": "Finance"}

    ts_doc_id = Column("TSDocID", Integer, primary_key=True)
    timesheet_no = Column(
        "TimesheetNo", Integer, ForeignKey("Finance.Timesheet.TimesheetNo")
    )
    document_id = Column(
        "DocumentID", Integer, ForeignKey("Common.Document.DocumentID")
    )
    position_id = Column("PositionID", Integer)
    is_deleted = Column("IsDeleted", Boolean)
    created_by = Column("CreatedBy", Integer)
    created_on = Column("CreatedOn", DateTime, default=datetime.now)
    created_from_ip = Column("CreatedFromIP", String(50))

    timesheet = relationship("Timesheet", back_populates="documents")
    document = relationship("Document")
