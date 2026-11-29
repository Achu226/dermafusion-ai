"""Tests for database models and repository operations."""

import pytest
import sys
from pathlib import Path
from datetime import datetime, date, timedelta
import json

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.models import (
    Patient, ConsentRecord, Visit, ImageRecord, SymptomRecord,
    PredictionRun, ModelMetadata, FollowUpObservation, TreatmentHistory,
    ClinicianNote, AppointmentRequest, AuditEvent,
)


# ---------------------------------------------------------------------------
# Patient CRUD
# ---------------------------------------------------------------------------

class TestPatientCRUD:
    def test_create_patient(self, db_session, sample_patient_data):
        patient = Patient(
            patient_id="DF-2025-10001",
            name=sample_patient_data["name"],
            age=sample_patient_data["age"],
            sex=sample_patient_data["sex"],
            medical_history=sample_patient_data["medical_history"],
            allergies=sample_patient_data["allergies"],
            medications=sample_patient_data["medications"],
            is_active=True,
        )
        db_session.add(patient)
        db_session.flush()

        assert patient.id is not None
        assert patient.patient_id == "DF-2025-10001"
        assert patient.name == "Test Patient"
        assert patient.age == 35
        assert patient.sex == "Female"
        assert patient.is_active is True

    def test_get_patient(self, db_session, created_patient):
        fetched = db_session.query(Patient).filter_by(
            patient_id=created_patient.patient_id
        ).first()
        assert fetched is not None
        assert fetched.name == "Arun Kumar"
        assert fetched.age == 40

    def test_update_patient(self, db_session, created_patient):
        created_patient.age = 41
        created_patient.medications = "Amlodipine 10mg"
        db_session.flush()

        fetched = db_session.get(Patient, created_patient.id)
        assert fetched.age == 41
        assert fetched.medications == "Amlodipine 10mg"

    def test_delete_patient(self, db_session, created_patient):
        """Soft-delete by setting is_active=False."""
        created_patient.is_active = False
        db_session.flush()

        fetched = db_session.get(Patient, created_patient.id)
        assert fetched.is_active is False

    def test_unique_patient_id(self, db_session):
        p1 = Patient(patient_id="DF-2025-99999", name="A", age=20, is_active=True)
        p2 = Patient(patient_id="DF-2025-99999", name="B", age=30, is_active=True)
        db_session.add(p1)
        db_session.flush()
        db_session.add(p2)
        with pytest.raises(Exception):
            db_session.flush()


# ---------------------------------------------------------------------------
# Visit
# ---------------------------------------------------------------------------

class TestVisit:
    def test_create_visit(self, db_session, created_patient):
        visit = Visit(
            patient_id=created_patient.id,
            visit_date=date.today(),
            visit_type="initial",
            chief_complaint="Skin rash",
            notes="First visit",
        )
        db_session.add(visit)
        db_session.flush()

        assert visit.id is not None
        assert visit.visit_type == "initial"
        assert visit.patient_id == created_patient.id

    def test_visit_types(self, db_session, created_patient):
        for vtype in ("initial", "followup"):
            visit = Visit(
                patient_id=created_patient.id,
                visit_date=date.today(),
                visit_type=vtype,
                chief_complaint="Test",
            )
            db_session.add(visit)
        db_session.flush()
        visits = db_session.query(Visit).filter_by(
            patient_id=created_patient.id
        ).all()
        assert len(visits) >= 2


# ---------------------------------------------------------------------------
# Symptom Record
# ---------------------------------------------------------------------------

class TestSymptomRecord:
    def test_create_symptom_record(self, db_session, created_patient, created_visit, sample_symptoms):
        record = SymptomRecord(
            visit_id=created_visit.id,
            patient_id=created_patient.id,
            main_symptoms=sample_symptoms["main_symptoms"],
            itching_severity=sample_symptoms["itching_severity"],
            pain_level=sample_symptoms["pain_level"],
            duration=sample_symptoms["duration"],
            duration_unit=sample_symptoms["duration_unit"],
            body_location=sample_symptoms["body_location"],
            redness=sample_symptoms["redness"],
            swelling=sample_symptoms["swelling"],
            scaling=sample_symptoms["scaling"],
            spread=sample_symptoms["spread"],
            history=sample_symptoms["history"],
            current_treatment=sample_symptoms["current_treatment"],
            clinical_notes=sample_symptoms["clinical_notes"],
            extracted_features=json.dumps({"symptoms": ["redness", "scaling"]}),
        )
        db_session.add(record)
        db_session.flush()

        assert record.id is not None
        assert record.itching_severity == 6
        assert record.body_location == "Left forearm"
        features = json.loads(record.extracted_features)
        assert "redness" in features["symptoms"]


# ---------------------------------------------------------------------------
# Prediction Run
# ---------------------------------------------------------------------------

class TestPredictionRun:
    def test_create_prediction(self, db_session, created_visit):
        img = ImageRecord(
            visit_id=created_visit.id,
            patient_id=created_visit.patient_id,
            filename="safe_img_001.jpg",
            original_filename="photo.jpg",
            file_path="storage/uploads/safe_img_001.jpg",
            file_size=150_000,
            mime_type="image/jpeg",
            width=224,
            height=224,
        )
        db_session.add(img)
        db_session.flush()

        pred = PredictionRun(
            visit_id=created_visit.id,
            image_id=img.id,
            model_name="efficientnet_b0",
            model_version="0.1.0",
            predicted_class="Psoriasis",
            confidence_score=0.82,
            top_predictions=json.dumps([
                {"class": "Psoriasis", "score": 0.82},
                {"class": "Eczema", "score": 0.10},
                {"class": "Contact Dermatitis", "score": 0.05},
            ]),
            is_demo=True,
        )
        db_session.add(pred)
        db_session.flush()

        assert pred.id is not None
        assert pred.predicted_class == "Psoriasis"
        assert pred.is_demo is True
        top = json.loads(pred.top_predictions)
        assert len(top) == 3


# ---------------------------------------------------------------------------
# Follow-up Observation
# ---------------------------------------------------------------------------

class TestFollowUp:
    def test_create_followup(self, db_session, created_patient, created_visit):
        followup_visit = Visit(
            patient_id=created_patient.id,
            visit_date=date.today() + timedelta(days=14),
            visit_type="followup",
            chief_complaint="Follow-up check",
        )
        db_session.add(followup_visit)
        db_session.flush()

        obs = FollowUpObservation(
            visit_id=followup_visit.id,
            patient_id=created_patient.id,
            previous_visit_id=created_visit.id,
            observation_date=date.today() + timedelta(days=14),
            symptoms_text="Rash improving, less itching",
            lesion_size_mm=12.5,
            response_category="improved",
            response_score=0.72,
            score_formula="weighted(symptom_delta=0.4, size_delta=0.3, clinician=0.3)",
            clinician_assessment="Responding well to treatment",
            notes="Continue current regimen",
        )
        db_session.add(obs)
        db_session.flush()

        assert obs.id is not None
        assert obs.response_category == "improved"
        assert obs.lesion_size_mm == 12.5
        assert obs.previous_visit_id == created_visit.id


# ---------------------------------------------------------------------------
# Treatment History
# ---------------------------------------------------------------------------

class TestTreatmentHistory:
    def test_create_treatment(self, db_session, created_patient, created_visit):
        treatment = TreatmentHistory(
            patient_id=created_patient.id,
            visit_id=created_visit.id,
            treatment_name="Betamethasone cream 0.1%",
            treatment_type="Topical corticosteroid",
            dosage="Apply thin layer",
            frequency="Twice daily",
            start_date=date.today(),
            end_date=None,
            is_active=True,
            prescribed_by="Dr. Meena",
            notes="Apply to affected area only",
        )
        db_session.add(treatment)
        db_session.flush()

        assert treatment.id is not None
        assert treatment.is_active is True
        assert treatment.treatment_name == "Betamethasone cream 0.1%"


# ---------------------------------------------------------------------------
# Appointment Request
# ---------------------------------------------------------------------------

class TestAppointmentRequest:
    def test_create_appointment(self, db_session, created_patient):
        appt = AppointmentRequest(
            patient_id=created_patient.id,
            doctor_name="Dr. Priya Sharma",
            doctor_specialty="Dermatology",
            clinic_name="City Skin Clinic",
            preferred_date=date.today() + timedelta(days=7),
            preferred_time="10:00 AM",
            reason="Consultation for skin rash",
            status="pending",
            contact_info="patient@example.com",
        )
        db_session.add(appt)
        db_session.flush()

        assert appt.id is not None
        assert appt.status == "pending"

    def test_update_appointment_status(self, db_session, created_patient):
        appt = AppointmentRequest(
            patient_id=created_patient.id,
            doctor_name="Dr. Test",
            doctor_specialty="Dermatology",
            clinic_name="Test Clinic",
            preferred_date=date.today(),
            reason="checkup",
            status="pending",
        )
        db_session.add(appt)
        db_session.flush()

        appt.status = "confirmed"
        db_session.flush()
        assert appt.status == "confirmed"


# ---------------------------------------------------------------------------
# Audit Event
# ---------------------------------------------------------------------------

class TestAuditEvent:
    def test_audit_logging(self, db_session):
        event = AuditEvent(
            event_type="patient_created",
            entity_type="patient",
            entity_id="DF-2025-00001",
            user_identifier="system",
            details=json.dumps({"action": "create", "fields": ["name", "age"]}),
            ip_hash="sha256:abc123",
        )
        db_session.add(event)
        db_session.flush()

        assert event.id is not None
        assert event.event_type == "patient_created"
        details = json.loads(event.details)
        assert details["action"] == "create"

    def test_audit_multiple_events(self, db_session):
        for etype in ("patient_created", "visit_created", "prediction_run"):
            event = AuditEvent(
                event_type=etype,
                entity_type="test",
                entity_id="1",
                user_identifier="system",
            )
            db_session.add(event)
        db_session.flush()
        events = db_session.query(AuditEvent).filter_by(entity_type="test").all()
        assert len(events) == 3


# ---------------------------------------------------------------------------
# Consent Record
# ---------------------------------------------------------------------------

class TestConsentRecord:
    def test_consent_record(self, db_session, created_patient):
        consent = ConsentRecord(
            patient_id=created_patient.id,
            consent_type="data_processing",
            consented=True,
            ip_hash="sha256:def456",
        )
        db_session.add(consent)
        db_session.flush()

        assert consent.id is not None
        assert consent.consented is True
        assert consent.consent_type == "data_processing"

    def test_consent_declined(self, db_session, created_patient):
        consent = ConsentRecord(
            patient_id=created_patient.id,
            consent_type="data_sharing",
            consented=False,
        )
        db_session.add(consent)
        db_session.flush()
        assert consent.consented is False


# ---------------------------------------------------------------------------
# Clinician Note
# ---------------------------------------------------------------------------

class TestClinicianNote:
    def test_clinician_note(self, db_session, created_patient, created_visit):
        note = ClinicianNote(
            visit_id=created_visit.id,
            patient_id=created_patient.id,
            author="Dr. Meena",
            note_type="assessment",
            content="Suspected psoriasis based on clinical presentation. "
                    "Recommend biopsy if no improvement in 4 weeks.",
        )
        db_session.add(note)
        db_session.flush()

        assert note.id is not None
        assert note.author == "Dr. Meena"
        assert "psoriasis" in note.content.lower()


# ---------------------------------------------------------------------------
# Relationships (cascade / foreign-key checks)
# ---------------------------------------------------------------------------

class TestRelationships:
    def test_patient_cascade(self, db_session):
        """Visits and symptoms should link back to the patient."""
        patient = Patient(
            patient_id="DF-2025-70001",
            name="Cascade Test",
            age=30,
            is_active=True,
        )
        db_session.add(patient)
        db_session.flush()

        visit = Visit(
            patient_id=patient.id,
            visit_date=date.today(),
            visit_type="initial",
            chief_complaint="Test",
        )
        db_session.add(visit)
        db_session.flush()

        symptom = SymptomRecord(
            visit_id=visit.id,
            patient_id=patient.id,
            main_symptoms="Itchy rash",
            itching_severity=5,
            pain_level=2,
        )
        db_session.add(symptom)
        db_session.flush()

        # Verify relationship via queries
        assert db_session.query(Visit).filter_by(patient_id=patient.id).count() >= 1
        assert db_session.query(SymptomRecord).filter_by(patient_id=patient.id).count() >= 1

    def test_image_visit_link(self, db_session, created_patient, created_visit):
        img = ImageRecord(
            visit_id=created_visit.id,
            patient_id=created_patient.id,
            filename="test_img.jpg",
            original_filename="photo.jpg",
            file_path="storage/uploads/test_img.jpg",
            file_size=100_000,
            mime_type="image/jpeg",
        )
        db_session.add(img)
        db_session.flush()

        fetched = db_session.query(ImageRecord).filter_by(
            visit_id=created_visit.id
        ).first()
        assert fetched is not None
        assert fetched.patient_id == created_patient.id
