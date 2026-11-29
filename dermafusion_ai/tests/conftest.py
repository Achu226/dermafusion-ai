"""Shared pytest fixtures for DermaFusion AI test suite."""

import pytest
import sys
import os
from pathlib import Path
from PIL import Image
import numpy as np
import io
import tempfile
from datetime import datetime, date, timedelta
import json

# Add project root to path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.database.models import (
    Base, Patient, ConsentRecord, Visit, ImageRecord, SymptomRecord,
    PredictionRun, ModelMetadata, FollowUpObservation, TreatmentHistory,
    ClinicianNote, AppointmentRequest, AuditEvent,
)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture(scope="session")
def test_db():
    """Create an in-memory test database with schema."""
    test_engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(test_engine)
    TestSession = sessionmaker(bind=test_engine)
    return TestSession


@pytest.fixture
def db_session(test_db):
    """Yield a test database session; rollback after test."""
    session = test_db()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def sample_image():
    """Create a sample 224x224 RGB test image."""
    img = Image.new("RGB", (224, 224), color=(128, 64, 32))
    return img


@pytest.fixture
def sample_image_small():
    """Create a very small image (quality-check trigger)."""
    return Image.new("RGB", (32, 32), color=(200, 200, 200))


@pytest.fixture
def sample_image_dark():
    """Create a very dark image (quality-check trigger)."""
    return Image.new("RGB", (224, 224), color=(5, 5, 5))


@pytest.fixture
def sample_image_bytes():
    """Create sample JPEG image bytes."""
    img = Image.new("RGB", (224, 224), color=(128, 64, 32))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf.getvalue()


@pytest.fixture
def sample_png_bytes():
    """Create sample PNG image bytes."""
    img = Image.new("RGB", (224, 224), color=(100, 150, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


@pytest.fixture
def sample_patient_data():
    """Sample patient registration data."""
    return {
        "name": "Test Patient",
        "age": 35,
        "sex": "Female",
        "medical_history": "No significant history",
        "allergies": "None known",
        "medications": "None",
    }


@pytest.fixture
def sample_symptoms():
    """Sample symptom record data."""
    return {
        "main_symptoms": "Red patches on arm",
        "itching_severity": 6,
        "pain_level": 3,
        "duration": "2",
        "duration_unit": "weeks",
        "body_location": "Left forearm",
        "redness": True,
        "swelling": False,
        "scaling": True,
        "spread": False,
        "history": "First occurrence",
        "current_treatment": "None",
        "clinical_notes": "Patient reports mild discomfort",
    }


@pytest.fixture
def sample_symptoms_followup():
    """Sample follow-up symptom data (improved)."""
    return {
        "main_symptoms": "Fading patches on arm",
        "itching_severity": 2,
        "pain_level": 1,
        "duration": "4",
        "duration_unit": "weeks",
        "body_location": "Left forearm",
        "redness": False,
        "swelling": False,
        "scaling": False,
        "spread": False,
        "history": "Improving with treatment",
        "current_treatment": "Topical corticosteroid",
        "clinical_notes": "Patient reports significant improvement",
    }


@pytest.fixture
def temp_storage(tmp_path):
    """Create temporary storage directory tree."""
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    reports = tmp_path / "reports"
    reports.mkdir()
    return tmp_path


@pytest.fixture
def created_patient(db_session):
    """Create and return a persisted patient row."""
    patient = Patient(
        patient_id="DF-2025-00001",
        name="Arun Kumar",
        age=40,
        sex="Male",
        medical_history="Mild hypertension",
        allergies="Penicillin",
        medications="Amlodipine 5mg",
        is_active=True,
    )
    db_session.add(patient)
    db_session.flush()
    return patient


@pytest.fixture
def created_visit(db_session, created_patient):
    """Create and return a persisted visit row."""
    visit = Visit(
        patient_id=created_patient.id,
        visit_date=date.today(),
        visit_type="initial",
        chief_complaint="Itchy red rash on forearm",
        notes="First consultation",
    )
    db_session.add(visit)
    db_session.flush()
    return visit
