"""SQLAlchemy ORM models for DermaFusion AI.

Every table used by the application is defined here.  Relationships are
declared so that queries can join across the schema naturally.  JSON
columns use SQLAlchemy's ``JSON`` type, which maps to TEXT on SQLite
and native JSONB on PostgreSQL — no code change required for migration.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


# ── helpers ───────────────────────────────────────────────────────────────

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Patient ───────────────────────────────────────────────────────────────

class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    age = Column(Integer)
    sex = Column(String(30))  # inclusive free-text
    medical_history = Column(Text, default="")
    allergies = Column(Text, default="")
    medications = Column(Text, default="")
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
    is_active = Column(Boolean, default=True)

    # relationships
    consents = relationship("ConsentRecord", back_populates="patient", cascade="all, delete-orphan")
    visits = relationship("Visit", back_populates="patient", cascade="all, delete-orphan")
    images = relationship("ImageRecord", back_populates="patient", cascade="all, delete-orphan")
    symptoms = relationship("SymptomRecord", back_populates="patient", cascade="all, delete-orphan")
    followups = relationship("FollowUpObservation", back_populates="patient", cascade="all, delete-orphan")
    treatments = relationship("TreatmentHistory", back_populates="patient", cascade="all, delete-orphan")
    clinician_notes = relationship("ClinicianNote", back_populates="patient", cascade="all, delete-orphan")
    appointments = relationship("AppointmentRequest", back_populates="patient", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Patient {self.patient_id} – {self.name}>"


# ── Consent ───────────────────────────────────────────────────────────────

class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    consent_type = Column(String(100), nullable=False)  # e.g. "data_processing", "image_storage"
    consented = Column(Boolean, nullable=False)
    timestamp = Column(DateTime, default=_utcnow)
    ip_hash = Column(String(16))

    patient = relationship("Patient", back_populates="consents")

    def __repr__(self) -> str:
        return f"<Consent patient_id={self.patient_id} type={self.consent_type}>"


# ── Visit ─────────────────────────────────────────────────────────────────

class Visit(Base):
    __tablename__ = "visits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    visit_date = Column(DateTime, default=_utcnow)
    visit_type = Column(String(20), default="initial")  # initial | followup
    chief_complaint = Column(Text, default="")
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=_utcnow)

    patient = relationship("Patient", back_populates="visits")
    images = relationship("ImageRecord", back_populates="visit", cascade="all, delete-orphan")
    symptoms = relationship("SymptomRecord", back_populates="visit", cascade="all, delete-orphan")
    predictions = relationship("PredictionRun", back_populates="visit", cascade="all, delete-orphan")
    followups = relationship("FollowUpObservation", back_populates="visit", cascade="all, delete-orphan", foreign_keys="[FollowUpObservation.visit_id]")
    treatments = relationship("TreatmentHistory", back_populates="visit", cascade="all, delete-orphan")
    clinician_notes = relationship("ClinicianNote", back_populates="visit", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Visit id={self.id} patient_id={self.patient_id} type={self.visit_type}>"


# ── Image ─────────────────────────────────────────────────────────────────

class ImageRecord(Base):
    __tablename__ = "image_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    visit_id = Column(Integer, ForeignKey("visits.id", ondelete="CASCADE"), nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(300), nullable=False)
    original_filename = Column(String(300))
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # bytes
    mime_type = Column(String(50))
    width = Column(Integer)
    height = Column(Integer)
    quality_score = Column(Float)
    uploaded_at = Column(DateTime, default=_utcnow)

    visit = relationship("Visit", back_populates="images")
    patient = relationship("Patient", back_populates="images")
    predictions = relationship("PredictionRun", back_populates="image", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<ImageRecord id={self.id} file={self.filename}>"


# ── Symptoms ──────────────────────────────────────────────────────────────

class SymptomRecord(Base):
    __tablename__ = "symptom_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    visit_id = Column(Integer, ForeignKey("visits.id", ondelete="CASCADE"), nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    main_symptoms = Column(Text, default="")
    itching_severity = Column(Integer, default=0)  # 0-10
    pain_level = Column(Integer, default=0)         # 0-10
    duration = Column(String(50))
    duration_unit = Column(String(20))  # days | weeks | months | years
    body_location = Column(String(200))
    redness = Column(Boolean, default=False)
    swelling = Column(Boolean, default=False)
    scaling = Column(Boolean, default=False)
    spread = Column(Boolean, default=False)
    history = Column(Text, default="")
    current_treatment = Column(Text, default="")
    clinical_notes = Column(Text, default="")
    extracted_features = Column(JSON, default=dict)  # NLP-extracted structured fields
    created_at = Column(DateTime, default=_utcnow)

    visit = relationship("Visit", back_populates="symptoms")
    patient = relationship("Patient", back_populates="symptoms")

    def __repr__(self) -> str:
        return f"<SymptomRecord id={self.id} visit_id={self.visit_id}>"


# ── Prediction ────────────────────────────────────────────────────────────

class PredictionRun(Base):
    __tablename__ = "prediction_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    visit_id = Column(Integer, ForeignKey("visits.id", ondelete="CASCADE"), nullable=False)
    image_id = Column(Integer, ForeignKey("image_records.id", ondelete="CASCADE"), nullable=False)
    model_name = Column(String(100), nullable=False)
    model_version = Column(String(50))
    predicted_class = Column(String(100))
    confidence_score = Column(Float)
    top_predictions = Column(JSON, default=list)  # [{class, score}, ...]
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)

    visit = relationship("Visit", back_populates="predictions")
    image = relationship("ImageRecord", back_populates="predictions")

    def __repr__(self) -> str:
        return f"<PredictionRun id={self.id} class={self.predicted_class}>"


# ── Model metadata ───────────────────────────────────────────────────────

class ModelMetadata(Base):
    __tablename__ = "model_metadata"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(100), nullable=False, unique=True)
    model_type = Column(String(50))  # image_classifier | multimodal | text_encoder
    version = Column(String(50))
    architecture = Column(String(100))
    num_classes = Column(Integer)
    class_mapping = Column(JSON, default=dict)
    dataset = Column(String(200))
    metrics = Column(JSON, default=dict)  # {accuracy, f1, ...}
    file_path = Column(String(500))
    created_at = Column(DateTime, default=_utcnow)

    def __repr__(self) -> str:
        return f"<ModelMetadata {self.model_name} v{self.version}>"


# ── Follow-up observation ─────────────────────────────────────────────────

class FollowUpObservation(Base):
    __tablename__ = "followup_observations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    visit_id = Column(Integer, ForeignKey("visits.id", ondelete="CASCADE"), nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    previous_visit_id = Column(Integer, ForeignKey("visits.id", ondelete="SET NULL"), nullable=True)
    observation_date = Column(DateTime, default=_utcnow)
    symptoms_text = Column(Text, default="")
    lesion_size_mm = Column(Float)
    response_category = Column(String(20), default="indeterminate")  # improved | stable | worsened | indeterminate
    response_score = Column(Float)
    score_formula = Column(Text)
    clinician_assessment = Column(Text, default="")
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=_utcnow)

    visit = relationship("Visit", back_populates="followups", foreign_keys=[visit_id])
    patient = relationship("Patient", back_populates="followups")
    previous_visit = relationship("Visit", foreign_keys=[previous_visit_id])

    def __repr__(self) -> str:
        return f"<FollowUp id={self.id} patient_id={self.patient_id} response={self.response_category}>"


# ── Treatment history ─────────────────────────────────────────────────────

class TreatmentHistory(Base):
    __tablename__ = "treatment_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    visit_id = Column(Integer, ForeignKey("visits.id", ondelete="CASCADE"), nullable=False)
    treatment_name = Column(String(200), nullable=False)
    treatment_type = Column(String(100))  # topical | oral | injection | phototherapy | other
    dosage = Column(String(100))
    frequency = Column(String(100))
    start_date = Column(Date)
    end_date = Column(Date)
    is_active = Column(Boolean, default=True)
    prescribed_by = Column(String(200))
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=_utcnow)

    patient = relationship("Patient", back_populates="treatments")
    visit = relationship("Visit", back_populates="treatments")

    def __repr__(self) -> str:
        return f"<Treatment id={self.id} name={self.treatment_name}>"


# ── Clinician notes ───────────────────────────────────────────────────────

class ClinicianNote(Base):
    __tablename__ = "clinician_notes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    visit_id = Column(Integer, ForeignKey("visits.id", ondelete="CASCADE"), nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    author = Column(String(200))
    note_type = Column(String(50))  # observation | diagnosis | recommendation
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=_utcnow)

    visit = relationship("Visit", back_populates="clinician_notes")
    patient = relationship("Patient", back_populates="clinician_notes")

    def __repr__(self) -> str:
        return f"<ClinicianNote id={self.id} type={self.note_type}>"


# ── Appointment request ──────────────────────────────────────────────────

class AppointmentRequest(Base):
    __tablename__ = "appointment_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    doctor_name = Column(String(200))
    doctor_specialty = Column(String(100))
    clinic_name = Column(String(300))
    preferred_date = Column(Date)
    preferred_time = Column(String(20))
    reason = Column(Text, default="")
    status = Column(String(20), default="pending")  # pending | confirmed | cancelled
    contact_info = Column(String(300))
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    patient = relationship("Patient", back_populates="appointments")

    def __repr__(self) -> str:
        return f"<Appointment id={self.id} status={self.status}>"


# ── Audit event ──────────────────────────────────────────────────────────

class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(String(50), nullable=False)  # create | read | update | delete | login
    entity_type = Column(String(50))  # patient | visit | image | prediction | ...
    entity_id = Column(String(50))
    user_identifier = Column(String(100))
    details = Column(JSON, default=dict)
    ip_hash = Column(String(16))
    timestamp = Column(DateTime, default=_utcnow, index=True)

    def __repr__(self) -> str:
        return f"<AuditEvent {self.event_type} {self.entity_type}:{self.entity_id}>"
