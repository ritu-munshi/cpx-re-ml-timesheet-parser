from sqlalchemy import Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class InvoiceDocument(Base):
    __tablename__ = "InvoiceDocument"
    __table_args__ = {"schema": "Finance"}

    invoice_document_id: Mapped[int] = mapped_column(
        "InvoiceDocumentID", Integer, primary_key=True
    )
    invoice_no: Mapped[str | None] = mapped_column(
        "InvoiceNo", String(40), ForeignKey("Finance.Invoice.InvoiceNo")
    )
    document_type_id: Mapped[int | None] = mapped_column(
        "DocumentTypeID",
        Integer,
        ForeignKey("Common.Lookup_DocumentType.DocumentTypeID"),
    )
    document_id: Mapped[int | None] = mapped_column("DocumentID", Integer)
    is_active: Mapped[bool | None] = mapped_column("IsActive", Boolean)
    created_by: Mapped[int | None] = mapped_column("CreatedBy", Integer)
    created_on: Mapped[DateTime | None] = mapped_column("CreatedOn", DateTime)
    created_from_ip: Mapped[str | None] = mapped_column("CreatedFromIP", String(40))
