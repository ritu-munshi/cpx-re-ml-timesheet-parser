from sqlalchemy import Integer, String, DateTime, Boolean, Date, Numeric, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class Invoice(Base):
    __tablename__ = "Invoice"
    __table_args__ = {"schema": "Finance"}

    invoice_no: Mapped[str] = mapped_column("InvoiceNo", String(40), primary_key=True)
    project_id: Mapped[int | None] = mapped_column(
        "ProjectID", Integer, ForeignKey("Finance.Project.ProjectID")
    )
    invoice_date: Mapped[Date | None] = mapped_column("InvoiceDate", Date)
    start_date: Mapped[Date | None] = mapped_column("StartDate", Date)
    end_date: Mapped[Date | None] = mapped_column("EndDate", Date)
    due_date: Mapped[Date | None] = mapped_column("DueDate", Date)
    invoice_type_id: Mapped[int | None] = mapped_column("InvoiceTypeID", Integer)
    void_notes: Mapped[str | None] = mapped_column("VoidNotes", String(255))
    is_void: Mapped[bool | None] = mapped_column("IsVoid", Boolean)
    memo_for_invoice_no: Mapped[str | None] = mapped_column(
        "MemoForInvoiceNo", String(40)
    )
    request_id: Mapped[int | None] = mapped_column("RequestID", Integer)
    created_by: Mapped[int | None] = mapped_column("CreatedBy", Integer)
    created_on: Mapped[DateTime | None] = mapped_column("CreatedOn", DateTime)
    created_from_ip: Mapped[str | None] = mapped_column("CreatedFromIP", String(40))
    void_modified_by: Mapped[int | None] = mapped_column("VoidModifiedBy", Integer)
    void_modified_on: Mapped[DateTime | None] = mapped_column(
        "VoidModifiedOn", DateTime
    )
    void_modified_from_ip: Mapped[str | None] = mapped_column(
        "VoidModifiedFromIP", String(40)
    )
    site_project_id: Mapped[int | None] = mapped_column("SiteProjectID", Integer)
    deliverable_id: Mapped[int | None] = mapped_column("DeliverableID", Integer)
    client_id: Mapped[int | None] = mapped_column("ClientID", Integer)
    invoice_amount: Mapped[Numeric | None] = mapped_column("InvoiceAmount", Numeric)
    reuse_period: Mapped[bool | None] = mapped_column("ReusePeriod", Boolean)
    group_type_id: Mapped[int | None] = mapped_column("GroupTypeID", Integer)
    group_int_param1: Mapped[int | None] = mapped_column("GroupIntParam1", Integer)
    group_str_param1: Mapped[str | None] = mapped_column("GroupStrParam1", String(200))
    modified_by: Mapped[int | None] = mapped_column("ModifiedBy", Integer)
    modified_on: Mapped[DateTime | None] = mapped_column("ModifiedOn", DateTime)
    modified_from_ip: Mapped[str | None] = mapped_column("ModifiedFromIP", String(40))
    invoice_ref_no: Mapped[str | None] = mapped_column("InvoiceRefNo", String(50))
    irn_no: Mapped[str | None] = mapped_column("IRNNo", String(100))
    timesheet_ref_no: Mapped[int | None] = mapped_column("TimesheetRefNo", Integer)
    purchase_order_no: Mapped[int | None] = mapped_column("PurchaseOrderNo", Integer)
    ldc_percentage: Mapped[int | None] = mapped_column("LDCPercentage", Integer)
    lut_no: Mapped[int | None] = mapped_column("LUTNo", Integer)
