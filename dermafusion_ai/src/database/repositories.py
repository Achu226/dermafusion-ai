"""Repository classes — thin data-access layer over the ORM models.

Each repository wraps a SQLAlchemy session and exposes typed CRUD helpers.
Callers pass an active session so that transaction management stays outside.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Sequence

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.database.models import (
    AppointmentRequest,
    AuditEvent,
    ClinicianNote,
    ConsentRecord,
    FollowUpObservation,
    ImageRecord,
    ModelMetadata,
    Patient,
    PredictionRun,
    SymptomRecord,
    TreatmentHistory,
    Visit,
)
from dermafusion_ai.src.utils.logging_config import logger


# ── Base ─────────────────────────────────────────────────────────────────

class BaseRepository:
    def __init__(self, session: Session) -> None:
        self.session = session


# ── Patient ───────────────────────────────────────────────────────────────

class PatientRepository(BaseRepository):
    def create(self, **kwargs) -> Patient:
        patient = Patient(**kwargs)
        self.session.add(patient)
        self.session.flush()
        logger.info("Created patient %s", patient.patient_id)
        return patient

    def get_by_id(self, pk: int) -> Patient | None:
        return self.session.get(Patient, pk)

    def get_by_patient_id(self, pid: str) -> Patient | None:
        return self.session.query(Patient).filter_by(patient_id=pid).first()

    def list_active(self, limit: int = 500) -> list[Patient]:
        return (
            self.session.query(Patient)
            .filter_by(is_active=True)
            .order_by(Patient.created_at.desc())
            .limit(limit)
            .all()
        )

    def search(self, query: str) -> list[Patient]:
        term = f"%{query}%"
        return (
            self.session.query(Patient)
            .filter(Patient.is_active == True)
            .filter(
                Patient.name.ilike(term) | Patient.patient_id.ilike(term)
            )
            .limit(100)
            .all()
        )

    def update(self, pk: int, **kwargs) -> Patient | None:
        patient = self.get_by_id(pk)
        if patient is None:
            return None
        for k, v in kwargs.items():
            setattr(patient, k, v)
        patient.updated_at = datetime.now(timezone.utc)
        self.session.flush()
        return patient

    def soft_delete(self, pk: int) -> bool:
        patient = self.get_by_id(pk)
        if patient is None:
            return False
        patient.is_active = False
        patient.updated_at = datetime.now(timezone.utc)
        self.session.flush()
        return True

    def count_active(self) -> int:
        return self.session.query(func.count(Patient.id)).filter_by(is_active=True).scalar()


# ── Consent ───────────────────────────────────────────────────────────────

class ConsentRepository(BaseRepository):
    def create(self, **kwargs) -> ConsentRecord:
        rec = ConsentRecord(**kwargs)
        self.session.add(rec)
        self.session.flush()
        return rec

    def for_patient(self, patient_pk: int) -> list[ConsentRecord]:
        return (
            self.session.query(ConsentRecord)
            .filter_by(patient_id=patient_pk)
            .order_by(ConsentRecord.timestamp.desc())
            .all()
        )


# ── Visit ─────────────────────────────────────────────────────────────────

class VisitRepository(BaseRepository):
    def create(self, **kwargs) -> Visit:
        visit = Visit(**kwargs)
        self.session.add(visit)
        self.session.flush()
        return visit

    def get_by_id(self, pk: int) -> Visit | None:
        return self.session.get(Visit, pk)

    def for_patient(self, patient_pk: int) -> list[Visit]:
        return (
            self.session.query(Visit)
            .filter_by(patient_id=patient_pk)
            .order_by(Visit.visit_date.desc())
            .all()
        )

    def recent(self, limit: int = 20) -> list[Visit]:
        return (
            self.session.query(Visit)
            .order_by(Visit.visit_date.desc())
            .limit(limit)
            .all()
        )

    def count_total(self) -> int:
        return self.session.query(func.count(Visit.id)).scalar()


# ── Image ─────────────────────────────────────────────────────────────────

class ImageRepository(BaseRepository):
    def create(self, **kwargs) -> ImageRecord:
        rec = ImageRecord(**kwargs)
        self.session.add(rec)
        self.session.flush()
        return rec

    def get_by_id(self, pk: int) -> ImageRecord | None:
        return self.session.get(ImageRecord, pk)

    def for_visit(self, visit_pk: int) -> list[ImageRecord]:
        return (
            self.session.query(ImageRecord)
            .filter_by(visit_id=visit_pk)
            .order_by(ImageRecord.uploaded_at)
            .all()
        )


# ── Symptoms ──────────────────────────────────────────────────────────────

class SymptomRepository(BaseRepository):
    def create(self, **kwargs) -> SymptomRecord:
        rec = SymptomRecord(**kwargs)
        self.session.add(rec)
        self.session.flush()
        return rec

    def for_visit(self, visit_pk: int) -> SymptomRecord | None:
        return (
            self.session.query(SymptomRecord)
            .filter_by(visit_id=visit_pk)
            .first()
        )

    def for_patient(self, patient_pk: int) -> list[SymptomRecord]:
        return (
            self.session.query(SymptomRecord)
            .filter_by(patient_id=patient_pk)
            .order_by(SymptomRecord.created_at.desc())
            .all()
        )


# ── Prediction ────────────────────────────────────────────────────────────

class PredictionRepository(BaseRepository):
    def create(self, **kwargs) -> PredictionRun:
        run = PredictionRun(**kwargs)
        self.session.add(run)
        self.session.flush()
        return run

    def for_visit(self, visit_pk: int) -> list[PredictionRun]:
        return (
            self.session.query(PredictionRun)
            .filter_by(visit_id=visit_pk)
            .order_by(PredictionRun.created_at.desc())
            .all()
        )

    def recent(self, limit: int = 20) -> list[PredictionRun]:
        return (
            self.session.query(PredictionRun)
            .order_by(PredictionRun.created_at.desc())
            .limit(limit)
            .all()
        )

    def count_total(self) -> int:
        return self.session.query(func.count(PredictionRun.id)).scalar()


# ── Model metadata ───────────────────────────────────────────────────────

class ModelMetadataRepository(BaseRepository):
    def upsert(self, model_name: str, **kwargs) -> ModelMetadata:
        existing = (
            self.session.query(ModelMetadata)
            .filter_by(model_name=model_name)
            .first()
        )
        if existing:
            for k, v in kwargs.items():
                setattr(existing, k, v)
            self.session.flush()
            return existing
        rec = ModelMetadata(model_name=model_name, **kwargs)
        self.session.add(rec)
        self.session.flush()
        return rec

    def get_by_name(self, model_name: str) -> ModelMetadata | None:
        return (
            self.session.query(ModelMetadata)
            .filter_by(model_name=model_name)
            .first()
        )

    def list_all(self) -> list[ModelMetadata]:
        return self.session.query(ModelMetadata).all()


# ── Follow-up observation ─────────────────────────────────────────────────

class FollowUpRepository(BaseRepository):
    def create(self, **kwargs) -> FollowUpObservation:
        rec = FollowUpObservation(**kwargs)
        self.session.add(rec)
        self.session.flush()
        return rec

    def for_patient(self, patient_pk: int) -> list[FollowUpObservation]:
        return (
            self.session.query(FollowUpObservation)
            .filter_by(patient_id=patient_pk)
            .order_by(FollowUpObservation.observation_date.asc())
            .all()
        )

    def count_recent(self, days: int = 7) -> int:
        from datetime import timedelta
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        return (
            self.session.query(func.count(FollowUpObservation.id))
            .filter(FollowUpObservation.created_at >= cutoff)
            .scalar()
        )


# ── Treatment history ─────────────────────────────────────────────────────

class TreatmentRepository(BaseRepository):
    def create(self, **kwargs) -> TreatmentHistory:
        rec = TreatmentHistory(**kwargs)
        self.session.add(rec)
        self.session.flush()
        return rec

    def for_patient(self, patient_pk: int) -> list[TreatmentHistory]:
        return (
            self.session.query(TreatmentHistory)
            .filter_by(patient_id=patient_pk)
            .order_by(TreatmentHistory.start_date.desc())
            .all()
        )

    def active_for_patient(self, patient_pk: int) -> list[TreatmentHistory]:
        return (
            self.session.query(TreatmentHistory)
            .filter_by(patient_id=patient_pk, is_active=True)
            .all()
        )


# ── Clinician notes ───────────────────────────────────────────────────────

class ClinicianNoteRepository(BaseRepository):
    def create(self, **kwargs) -> ClinicianNote:
        note = ClinicianNote(**kwargs)
        self.session.add(note)
        self.session.flush()
        return note

    def for_patient(self, patient_pk: int) -> list[ClinicianNote]:
        return (
            self.session.query(ClinicianNote)
            .filter_by(patient_id=patient_pk)
            .order_by(ClinicianNote.created_at.desc())
            .all()
        )


# ── Appointment requests ─────────────────────────────────────────────────

class AppointmentRepository(BaseRepository):
    def create(self, **kwargs) -> AppointmentRequest:
        req = AppointmentRequest(**kwargs)
        self.session.add(req)
        self.session.flush()
        return req

    def for_patient(self, patient_pk: int) -> list[AppointmentRequest]:
        return (
            self.session.query(AppointmentRequest)
            .filter_by(patient_id=patient_pk)
            .order_by(AppointmentRequest.created_at.desc())
            .all()
        )

    def update_status(self, pk: int, status: str) -> AppointmentRequest | None:
        req = self.session.get(AppointmentRequest, pk)
        if req is None:
            return None
        req.status = status
        req.updated_at = datetime.now(timezone.utc)
        self.session.flush()
        return req


# ── Audit events ──────────────────────────────────────────────────────────

class AuditRepository(BaseRepository):
    def log(
        self,
        event_type: str,
        entity_type: str,
        entity_id: Any = None,
        user_identifier: str = "system",
        details: dict | None = None,
        ip_hash: str | None = None,
    ) -> AuditEvent:
        ev = AuditEvent(
            event_type=event_type,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            user_identifier=user_identifier,
            details=details or {},
            ip_hash=ip_hash,
        )
        self.session.add(ev)
        self.session.flush()
        return ev

    def recent(self, limit: int = 50) -> list[AuditEvent]:
        return (
            self.session.query(AuditEvent)
            .order_by(AuditEvent.timestamp.desc())
            .limit(limit)
            .all()
        )
