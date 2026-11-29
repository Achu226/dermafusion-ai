"""Generate synthetic demo patients, visits, symptoms, and follow-ups."""
import sys
from pathlib import Path
from datetime import datetime, timedelta
import random

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.database.db import get_session
from src.database import models as M
from config import DISEASE_CLASSES

_DEMO_NAMES = [
    ("Aarav Sharma", 34, "Male"),
    ("Priya Sundaram", 28, "Female"),
    ("Rajesh Kumar", 45, "Male"),
    ("Ananya Patel", 22, "Female"),
    ("Vikram Singh", 51, "Male"),
    ("Meenakshi Iyer", 39, "Female"),
    ("Arjun Nair", 29, "Male"),
    ("Deepika Ramesh", 42, "Female"),
    ("Karan Malhotra", 33, "Male"),
    ("Sunita Roy", 58, "Female"),
]

_HISTORIES = [
    "No significant past medical history.",
    "History of mild asthma.",
    "Type 2 diabetes mellitus, well controlled.",
    "Seasonal allergic rhinitis.",
    "Previous contact dermatitis from cosmetics.",
]


def generate_demo_patients():
    """Generate 10 synthetic demo patients with visits and predictions."""
    with get_session() as session:
        # Check if demo patients already exist
        existing = session.query(M.Patient).count()
        if existing >= 10:
            return

        year = datetime.now().strftime("%Y")

        for idx, (name, age, sex) in enumerate(_DEMO_NAMES, start=1):
            patient_id = f"DF-{year}-{idx:05d}"

            # Check if patient exists
            p = session.query(M.Patient).filter_by(patient_id=patient_id).first()
            if p:
                continue

            patient = M.Patient(
                patient_id=patient_id,
                name=name,
                age=age,
                sex=sex,
                medical_history=random.choice(_HISTORIES),
                allergies="None reported",
                medications="None",
                is_active=True,
            )
            session.add(patient)
            session.flush()

            # Create 1-2 visits
            for v_idx in range(random.randint(1, 2)):
                days_offset = random.randint(5, 60) if v_idx == 0 else random.randint(1, 10)
                visit_date = datetime.utcnow() - timedelta(days=days_offset)
                visit = M.Visit(
                    patient_id=patient.id,
                    visit_date=visit_date,
                    visit_type="initial" if v_idx == 0 else "followup",
                    chief_complaint=f"Localized skin lesion on {random.choice(['face', 'arm', 'back', 'leg'])} with itching.",
                )
                session.add(visit)
                session.flush()

                # Symptom record
                symptom = M.SymptomRecord(
                    visit_id=visit.id,
                    patient_id=patient.id,
                    main_symptoms="Pruritic erythematous plaque with scaling.",
                    itching_severity=random.randint(3, 9),
                    pain_level=random.randint(0, 5),
                    duration=str(random.randint(1, 4)),
                    duration_unit="weeks",
                    body_location=random.choice(["Face", "Forearm", "Back", "Lower Legs"]),
                    redness=True,
                    swelling=False,
                    scaling=True,
                    spread=False,
                )
                session.add(symptom)

                # Image record
                image_rec = M.ImageRecord(
                    visit_id=visit.id,
                    patient_id=patient.id,
                    filename="demo_lesion.jpg",
                    original_filename="demo_lesion.jpg",
                    file_path="storage/uploads/demo_lesion.jpg",
                    file_size=102400,
                    mime_type="image/jpeg",
                    quality_score=0.95,
                )
                session.add(image_rec)
                session.flush()

                # Prediction run
                pred_class = random.choice(DISEASE_CLASSES)
                conf = round(random.uniform(0.5, 0.92), 4)
                pred = M.PredictionRun(
                    visit_id=visit.id,
                    image_id=image_rec.id,
                    model_name="efficientnet_b0_demo",
                    model_version="1.0.0",
                    predicted_class=pred_class,
                    confidence_score=conf,
                    is_demo=True,
                )
                session.add(pred)

                # Followup observation for second visit
                if v_idx > 0:
                    followup = M.FollowUpObservation(
                        visit_id=visit.id,
                        patient_id=patient.id,
                        observation_date=visit_date,
                        symptoms_text="Itching decreased, redness subsiding.",
                        response_category=random.choice(["improved", "stable"]),
                        response_score=0.75,
                        clinician_assessment="Positive Response",
                    )
                    session.add(followup)

        session.commit()


if __name__ == "__main__":
    generate_demo_patients()
    print("Demo patients generated successfully.")
