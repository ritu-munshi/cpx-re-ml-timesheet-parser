from sqlalchemy import (
    Integer,
    String,
    DateTime,
    Boolean,
    Date,
    Numeric,
    Time,
    BigInteger,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class Project(Base):
    __tablename__ = "Project"
    __table_args__ = {"schema": "Finance"}

    project_id: Mapped[int] = mapped_column("ProjectID", Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column("EmployeeID", Integer, nullable=False)
    client_id: Mapped[int] = mapped_column("ClientID", Integer, nullable=False)
    reference_no: Mapped[str | None] = mapped_column("ReferenceNo", String(100))
    vendor_id: Mapped[int | None] = mapped_column("VendorID", Integer)
    vendor_contact_id: Mapped[int | None] = mapped_column("VendorContactID", Integer)
    end_client_id: Mapped[int | None] = mapped_column("EndClientID", Integer)
    end_client_contact_id: Mapped[int | None] = mapped_column(
        "EndClientContactID", Integer
    )
    address1: Mapped[str | None] = mapped_column("Address1", String(80))
    address2: Mapped[str | None] = mapped_column("Address2", String(80))
    city: Mapped[str | None] = mapped_column("City", String(40))
    state_id: Mapped[int | None] = mapped_column("StateID", Integer)
    province: Mapped[str | None] = mapped_column("Province", String(20))
    zip_code: Mapped[str | None] = mapped_column("ZipCode", String(15))
    country_id: Mapped[int | None] = mapped_column("CountryID", Integer)
    work_no_with_ext: Mapped[str | None] = mapped_column("WorkNoWithExt", String(20))
    work_email_id: Mapped[str | None] = mapped_column("WorkEmailID", String(80))
    sales_manager_id: Mapped[int | None] = mapped_column("SalesManagerID", Integer)
    is_referred: Mapped[bool | None] = mapped_column("IsReferred", Boolean)
    recruiter_id: Mapped[int | None] = mapped_column("RecruiterID", Integer)
    client_payment_terms: Mapped[int | None] = mapped_column(
        "ClientPaymentTerms", Integer
    )
    vendor_payment_terms: Mapped[int | None] = mapped_column(
        "VendorPaymentTerms", Integer
    )
    attention: Mapped[str | None] = mapped_column("Attention", String(50))
    start_date: Mapped[Date | None] = mapped_column("StartDate", Date)
    scheduled_end_date: Mapped[Date | None] = mapped_column("ScheduledEndDate", Date)
    termination_date: Mapped[Date | None] = mapped_column("TerminationDate", Date)
    timesheet_template_id: Mapped[int | None] = mapped_column(
        "TimesheetTemplateID", Integer
    )
    timesheet_frequency_id: Mapped[int | None] = mapped_column(
        "TimesheetFrequencyID", Integer
    )
    invoice_frequency_id: Mapped[int | None] = mapped_column(
        "InvoiceFrequencyID", Integer
    )
    first_invoice_date: Mapped[Date | None] = mapped_column("FirstInvoiceDate", Date)
    timesheet_notes: Mapped[str | None] = mapped_column("TimesheetNotes", String(1000))
    invoice_notes: Mapped[str | None] = mapped_column("InvoiceNotes", String(255))
    add_po_number_to_invoice: Mapped[bool | None] = mapped_column(
        "AddPONumberToInvoice", Boolean
    )
    invoice_flag_id: Mapped[int | None] = mapped_column("InvoiceFlagID", Integer)
    invoice_method_id: Mapped[int | None] = mapped_column("InvoiceMethodID", Integer)
    referral_pay_type_id: Mapped[int | None] = mapped_column(
        "ReferralPayTypeID", Integer
    )
    referred_by_id: Mapped[int | None] = mapped_column("ReferredByID", Integer)
    billing_field1: Mapped[str | None] = mapped_column("BillingField1", String(200))
    billing_field2: Mapped[str | None] = mapped_column("BillingField2", String(100))
    is_allows_expense_reimburse: Mapped[bool | None] = mapped_column(
        "IsAllowsExpenseReimburse", Boolean
    )
    is_allows_travel_expense: Mapped[bool | None] = mapped_column(
        "IsAllowsTravelExpense", Boolean
    )
    referral_fee: Mapped[Numeric | None] = mapped_column("ReferralFee", Numeric)
    domain_type_id: Mapped[int | None] = mapped_column("DomainTypeID", Integer)
    job_title: Mapped[str | None] = mapped_column("JobTitle", String(255))
    sales_bonus: Mapped[Numeric | None] = mapped_column("SalesBonus", Numeric)
    recruiter_bonus: Mapped[Numeric | None] = mapped_column("RecruiterBonus", Numeric)
    bdm_bonus: Mapped[Numeric | None] = mapped_column("BDMBonus", Numeric)
    account_manager_bonus: Mapped[Numeric | None] = mapped_column(
        "AccountManagerBonus", Numeric
    )
    work_sheet_document_id: Mapped[int | None] = mapped_column(
        "WorkSheetDocumentID", Integer
    )
    po_document_id: Mapped[int | None] = mapped_column("PODocumentID", Integer)
    per_diem_document_id: Mapped[int | None] = mapped_column(
        "PerDiemDocumentID", Integer
    )
    expense: Mapped[Numeric | None] = mapped_column("Expense", Numeric)
    expense_notes: Mapped[str | None] = mapped_column("ExpenseNotes", String(100))
    benefit_expense: Mapped[Numeric | None] = mapped_column("BenefitExpense", Numeric)
    benefit_expense_notes: Mapped[str | None] = mapped_column(
        "BenefitExpenseNotes", String(100)
    )
    is_hold_reminder: Mapped[bool | None] = mapped_column("IsHoldReminder", Boolean)
    hold_description: Mapped[str | None] = mapped_column("HoldDescription", String(255))
    end_client_name_ref: Mapped[str | None] = mapped_column(
        "EndClientNameRef", String(50)
    )
    do_not_bill: Mapped[bool | None] = mapped_column("DoNotBill", Boolean)
    reference_id: Mapped[str | None] = mapped_column("ReferenceID", String(20))
    actual_start_date: Mapped[Date | None] = mapped_column("ActualStartDate", Date)
    worker_comp_state_id: Mapped[int | None] = mapped_column(
        "WorkerCompStateID", Integer
    )
    worker_comp_code: Mapped[int | None] = mapped_column("WorkerCompCode", Integer)
    billing_contact1: Mapped[int | None] = mapped_column("BillingContact1", Integer)
    billing_contact2: Mapped[int | None] = mapped_column("BillingContact2", Integer)
    ts_approver_client: Mapped[int | None] = mapped_column("TSApproverClient", Integer)
    ts_approver_alternate: Mapped[int | None] = mapped_column(
        "TSApproverAlternate", Integer
    )
    ts_submit_by_employee: Mapped[bool | None] = mapped_column(
        "TSSubmitByEmployee", Boolean
    )
    ts0_hour_approval_required: Mapped[bool | None] = mapped_column(
        "TS0HourApprovalRequired", Boolean
    )
    is_time_entry_required: Mapped[bool | None] = mapped_column(
        "IsTimeEntryRequired", Boolean
    )
    start_time: Mapped[Time | None] = mapped_column("StartTime", Time)
    meal_time_start: Mapped[Time | None] = mapped_column("MealTimeStart", Time)
    meal_time_end: Mapped[Time | None] = mapped_column("MealTimeEnd", Time)
    end_time: Mapped[Time | None] = mapped_column("EndTime", Time)
    is_grouped_invoice: Mapped[bool | None] = mapped_column("IsGroupedInvoice", Boolean)
    group_id: Mapped[int | None] = mapped_column("GroupID", Integer)
    invoice_fax_number: Mapped[str | None] = mapped_column(
        "InvoiceFaxNumber", String(15)
    )
    invoice_email_id: Mapped[str | None] = mapped_column("InvoiceEmailID", String(255))
    location_id: Mapped[int | None] = mapped_column("LocationID", Integer)
    income_account_id: Mapped[int | None] = mapped_column("IncomeAccountID", Integer)
    submit_id: Mapped[int | None] = mapped_column("SubmitID", Integer)
    vms_ref_id: Mapped[str | None] = mapped_column("VMSRefID", String(100))
    placement_type_id: Mapped[int | None] = mapped_column("PlacementTypeID", Integer)
    falloff_date: Mapped[Date | None] = mapped_column("FalloffDate", Date)
    fall_off_reason_id: Mapped[int | None] = mapped_column("FallOffReasonID", Integer)
    is_produce_replacement: Mapped[bool | None] = mapped_column(
        "IsProduceReplacement", Boolean
    )
    is_credit_issuesto_client: Mapped[bool | None] = mapped_column(
        "IsCreditIssuestoClient", Boolean
    )
    credit_amount: Mapped[Numeric | None] = mapped_column("CreditAmount", Numeric)
    fall_off_notes: Mapped[str | None] = mapped_column("FallOffNotes", String(500))
    offboard_doc_id: Mapped[int | None] = mapped_column("OffboardDocID", Integer)
    brc_start_date: Mapped[Date | None] = mapped_column("BRCStartDate", Date)
    brc_end_date: Mapped[Date | None] = mapped_column("BRCEndDate", Date)
    department_id: Mapped[int | None] = mapped_column(
        "DepartmentID", Integer, ForeignKey("Client.ClientCostCenter.CostCenterID")
    )
    cost_center_id: Mapped[int | None] = mapped_column(
        "CostCenterID", Integer, ForeignKey("Client.ClientCostCenter.CostCenterID")
    )
    is_signup_bonus: Mapped[bool | None] = mapped_column("IsSignupBonus", Boolean)
    sign_up_amount: Mapped[Numeric | None] = mapped_column("SignUpAmount", Numeric)
    is_relocation_expense: Mapped[bool | None] = mapped_column(
        "IsRelocationExpense", Boolean
    )
    relocation_amount: Mapped[Numeric | None] = mapped_column(
        "RelocationAmount", Numeric
    )
    is_guarantee_included: Mapped[bool | None] = mapped_column(
        "IsGuaranteeIncluded", Boolean
    )
    guarantee_type_id: Mapped[int | None] = mapped_column("GuaranteeTypeID", Integer)
    guarantee_ends_after: Mapped[int | None] = mapped_column(
        "GuaranteeEndsAfter", Integer
    )
    unit_assignment_id: Mapped[str | None] = mapped_column(
        "UnitAssignmentID", String(50)
    )
    unit_type_id: Mapped[int | None] = mapped_column("UnitTypeID", Integer)
    unit_stage_id: Mapped[int | None] = mapped_column("UnitStageID", Integer)
    is_grouped_by_parent: Mapped[bool | None] = mapped_column(
        "IsGroupedByParent", Boolean
    )
    parent_client_id: Mapped[int | None] = mapped_column("ParentClientID", Integer)
    company_id: Mapped[int | None] = mapped_column("CompanyID", Integer)
    no_of_units: Mapped[int | None] = mapped_column("NoOfUnits", Integer)
    assignment_id: Mapped[int | None] = mapped_column("AssignmentID", BigInteger)
    comm_rate1: Mapped[Numeric | None] = mapped_column("CommRate1", Numeric)
    comm_rate2: Mapped[Numeric | None] = mapped_column("CommRate2", Numeric)
    business_type_id: Mapped[int | None] = mapped_column("BusinessTypeID", Integer)
    is_te_approval_need: Mapped[bool | None] = mapped_column(
        "IsTEApprovalNeed", Boolean
    )
    te_approver_id: Mapped[int | None] = mapped_column("TEApproverID", Integer)
    ob_classification_id: Mapped[int | None] = mapped_column(
        "OBClassificationID", Integer
    )
    is_multiple_shift: Mapped[bool | None] = mapped_column("IsMultipleShift", Boolean)
    shift_schedule_id: Mapped[int | None] = mapped_column("ShiftScheduleID", Integer)
    standard_hours: Mapped[Numeric | None] = mapped_column(
        "StandardHours", Numeric(18, 2)
    )
    min_guarant_hours: Mapped[Numeric | None] = mapped_column(
        "MinGuarantHours", Numeric(18, 2)
    )
    travel_bonus: Mapped[Numeric | None] = mapped_column("TravelBonus", Numeric)
    completion_bonus: Mapped[Numeric | None] = mapped_column("CompletionBonus", Numeric)
    additional_bonus: Mapped[Numeric | None] = mapped_column("AdditionalBonus", Numeric)
    created_by: Mapped[int | None] = mapped_column("CreatedBy", Integer)
    created_on: Mapped[DateTime | None] = mapped_column("CreatedOn", DateTime)
    created_from_ip: Mapped[str | None] = mapped_column("CreatedFromIP", String(40))
    modified_by: Mapped[int | None] = mapped_column("ModifiedBy", Integer)
    modified_on: Mapped[DateTime | None] = mapped_column("ModifiedOn", DateTime)
    modified_from_ip: Mapped[str | None] = mapped_column("ModifiedFromIP", String(40))
    is_remote_location: Mapped[bool | None] = mapped_column("IsRemoteLocation", Boolean)
    benefit_eligibility_class_id: Mapped[int | None] = mapped_column(
        "BenefitEligibilityClassID", Integer
    )
    benefit_eligibility_date: Mapped[DateTime | None] = mapped_column(
        "BenefitEligibilityDate", DateTime
    )
    orientation_document_id: Mapped[int | None] = mapped_column(
        "OrientationDocumentID", Integer
    )
    noof_shifts: Mapped[int | None] = mapped_column("NoofShifts", Integer)
    shift_start: Mapped[Time | None] = mapped_column("ShiftStart", Time)
    shift_ends: Mapped[Time | None] = mapped_column("ShiftEnds", Time)
    county_id: Mapped[int | None] = mapped_column("CountyID", Integer)
    is_alternate_work_week: Mapped[bool | None] = mapped_column(
        "IsAlternateWorkWeek", Boolean
    )
