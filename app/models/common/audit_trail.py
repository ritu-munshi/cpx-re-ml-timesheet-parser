"""
SQLAlchemy model for audit trail information.

This module defines the AuditTrail model, which stores audit logs for
changes in the system.
"""

from sqlalchemy import (
    BigInteger,
    Integer,
    String,
    Date,
    DateTime,
    DECIMAL,
    Boolean,
)
from sqlalchemy.orm import mapped_column
from app.core.database import Base


class AuditTrail(Base):
    """
    SQLAlchemy model for the AuditTrail table.

    Stores audit logs for changes in the system.
    """

    __tablename__ = "AuditTrail"
    __table_args__ = {"schema": "Common"}

    audit_id = mapped_column("AuditID", BigInteger, primary_key=True)
    item_id = mapped_column("ItemID", Integer, nullable=True)
    title = mapped_column("Title", String(255), nullable=True)
    parameter_id = mapped_column("ParameterID", Integer, nullable=True)
    parent_param_id = mapped_column("ParentParamID", Integer, nullable=True)
    int_parameter1 = mapped_column("intParameter1", Integer, nullable=True)
    int_parameter2 = mapped_column("intParameter2", Integer, nullable=True)
    dt_parameter1 = mapped_column("dtParameter1", Date, nullable=True)
    dt_parameter2 = mapped_column("dtParameter2", Date, nullable=True)
    str_parameter1 = mapped_column("strParameter1", String(50), nullable=True)
    str_parameter2 = mapped_column("strParameter2", String(50), nullable=True)
    dec_parameter1 = mapped_column("decParameter1", DECIMAL(18, 4), nullable=True)
    dec_parameter2 = mapped_column("decParameter2", DECIMAL(18, 4), nullable=True)
    created_by = mapped_column("CreatedBy", Integer, nullable=True)
    created_on = mapped_column("CreatedOn", DateTime, nullable=True)
    created_from_ip = mapped_column("CreatedFromIP", String(40), nullable=True)
    display_name = mapped_column("DisplayName", String(255), nullable=True)
    file_path_name = mapped_column("FilePathName", String(255), nullable=True)
    file_path_id = mapped_column("FilePathID", Integer, nullable=True)
    is_failed = mapped_column("IsFailed", Boolean, nullable=True)
