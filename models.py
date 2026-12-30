from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func,
)

from connection import Base


# ==========================================
# 1. PRISONERS
# ==========================================

class Prisoner(Base):
    __tablename__ = "prisoners"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    national_id = Column(String, unique=True)
    age = Column(Integer)
    crime = Column(String)
    sentence = Column(String)
    cell_number = Column(String)
    status = Column(String, default="Active")
    is_archived = Column(Boolean, nullable=False, default=False, server_default="0")
    archived_at = Column(String)
    archive_reason = Column(String)
    previous_status = Column(String)


# ==========================================
# 2. EMPLOYEES
# ==========================================

class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    username = Column(String, unique=True, nullable=False)
    password = Column(String, nullable=False)
    job_title = Column(String)
    phone = Column(String)
    status = Column(String, default="Active")


# ==========================================
# 3. CELLS
# ==========================================

class Cell(Base):
    __tablename__ = "cells"

    id = Column(Integer, primary_key=True, index=True)
    cell_number = Column(String, nullable=False, unique=True)
    block_name = Column(String)
    capacity = Column(Integer, default=1)
    status = Column(String, default="Available")
    notes = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())

    __table_args__ = (CheckConstraint("capacity > 0"),)


# ==========================================
# 4. VISITS
# ==========================================

class Visit(Base):
    __tablename__ = "visits"

    id = Column(Integer, primary_key=True, index=True)
    prisoner_id = Column(
        Integer, ForeignKey("prisoners.id", ondelete="RESTRICT"), nullable=False
    )
    visitor_name = Column(String, nullable=False)
    visitor_national_id = Column(String)
    visitor_phone = Column(String)
    relationship = Column(String)
    visit_date = Column(String, nullable=False)
    start_time = Column(String)
    end_time = Column(String)
    status = Column(String, default="Scheduled")
    notes = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 5. MEDICAL RECORDS
# ==========================================

class MedicalRecord(Base):
    __tablename__ = "medical_records"

    id = Column(Integer, primary_key=True, index=True)
    prisoner_id = Column(
        Integer, ForeignKey("prisoners.id", ondelete="RESTRICT"), nullable=False
    )
    record_date = Column(String, nullable=False)
    record_type = Column(String)
    diagnosis = Column(String)
    treatment = Column(String)
    doctor_name = Column(String)
    notes = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 6. COURT CASES
# ==========================================

class CourtCase(Base):
    __tablename__ = "court_cases"

    id = Column(Integer, primary_key=True, index=True)
    prisoner_id = Column(
        Integer, ForeignKey("prisoners.id", ondelete="RESTRICT"), nullable=False
    )
    case_number = Column(String, index=True)
    court_name = Column(String)
    case_type = Column(String)
    crime_description = Column(String)
    registration_date = Column(String)
    referring_authority = Column(String)

    # Existing judgment fields are retained for compatibility with current data.
    judgment = Column(String)
    judgment_date = Column(String)
    sentence_type = Column(String)
    sentence_duration = Column(String)
    execution_status = Column(String, nullable=False, default="Pending", server_default="Pending")

    case_status = Column(String, default="Open", server_default="Open")
    notes = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 7. COURT HEARINGS
# ==========================================

class CourtHearing(Base):
    __tablename__ = "court_hearings"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(
        Integer, ForeignKey("court_cases.id", ondelete="RESTRICT"), nullable=False,
        index=True,
    )
    hearing_date = Column(String, nullable=False, index=True)
    hearing_time = Column(String)
    court_name = Column(String)
    judge_name = Column(String)
    chamber = Column(String)
    hearing_type = Column(String)
    outcome = Column(String)
    next_hearing_date = Column(String)
    status = Column(String, nullable=False, default="Scheduled", server_default="Scheduled")
    notes = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 8. COURT APPEALS
# ==========================================

class CourtAppeal(Base):
    __tablename__ = "court_appeals"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(
        Integer, ForeignKey("court_cases.id", ondelete="RESTRICT"), nullable=False,
        index=True,
    )
    appeal_number = Column(String)
    appeal_type = Column(String)
    appeal_date = Column(String, nullable=False)
    appeal_court = Column(String)
    status = Column(String, nullable=False, default="Pending", server_default="Pending")
    decision = Column(String)
    decision_date = Column(String)
    notes = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 9. COURT DOCUMENTS
# ==========================================

class CourtDocument(Base):
    __tablename__ = "court_documents"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(
        Integer, ForeignKey("court_cases.id", ondelete="RESTRICT"), nullable=False,
        index=True,
    )
    document_type = Column(String)
    title = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    document_date = Column(String)
    notes = Column(String)
    uploaded_by = Column(
        Integer, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 10. PRISON MOVEMENTS
# ==========================================

class PrisonMovement(Base):
    __tablename__ = "prison_movements"

    id = Column(Integer, primary_key=True, index=True)
    prisoner_id = Column(
        Integer, ForeignKey("prisoners.id", ondelete="RESTRICT"), nullable=False
    )
    movement_type = Column(String, nullable=False)
    movement_date = Column(String, nullable=False)
    destination = Column(String)
    reason = Column(String)
    authorized_by = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"))
    notes = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 11. RELEASES
# ==========================================

class ReleaseRecord(Base):
    __tablename__ = "releases"

    id = Column(Integer, primary_key=True, index=True)
    prisoner_id = Column(
        Integer, ForeignKey("prisoners.id", ondelete="RESTRICT"), nullable=False
    )
    release_date = Column(String, nullable=False)
    release_type = Column(String)
    authorized_by = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"))
    notes = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 12. DEATHS
# ==========================================

class Death(Base):
    __tablename__ = "deaths"

    id = Column(Integer, primary_key=True, index=True)
    prisoner_id = Column(
        Integer, ForeignKey("prisoners.id", ondelete="RESTRICT"), nullable=False
    )
    death_date = Column(String, nullable=False)
    death_time = Column(String)
    cause = Column(String)
    location = Column(String)
    reported_by = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"))
    notes = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 13. AUDIT LOGS
# ==========================================

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"))
    action = Column(String, nullable=False)
    table_name = Column(String)
    record_id = Column(Integer)
    details = Column(String)
    created_at = Column(String, server_default=func.current_timestamp())


# ==========================================
# 14. MILITARY RANKS
# ==========================================

class MilitaryRank(Base):
    __tablename__ = "military_ranks"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    sort_order = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True, server_default="1")
    created_at = Column(String, server_default=func.current_timestamp())

    __table_args__ = (
        UniqueConstraint("name", "category", name="uq_military_rank_name_category"),
        CheckConstraint("category IN ('Officer', 'Enlisted')", name="ck_military_rank_category"),
        CheckConstraint("is_active IN (0, 1)", name="ck_military_rank_active"),
    )


# ==========================================
# 15. MILITARY PERSONNEL
# ==========================================

class MilitaryPersonnel(Base):
    __tablename__ = "military_personnel"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(
        Integer, ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False,
        unique=True,
    )
    military_number = Column(String, unique=True)
    # Legacy text field is retained for compatibility with existing records.
    rank = Column(String)
    rank_id = Column(
        Integer, ForeignKey("military_ranks.id", ondelete="RESTRICT"), nullable=True
    )
    category = Column(String, nullable=False)
    department = Column(String)
    position = Column(String)
    status = Column(String, nullable=False, default="Active")
    created_at = Column(String, server_default=func.current_timestamp())
