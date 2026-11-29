"""Skin Analysis page — Module 3 & 4: Image upload, quality check, symptom input, analysis."""
import streamlit as st
import json
import uuid
import shutil
from datetime import datetime
from pathlib import Path
from PIL import Image
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import (
    DEMO_MODE, STORAGE_DIR, ALLOWED_IMAGE_EXTENSIONS, MAX_UPLOAD_SIZE_MB,
    DISEASE_CLASSES, IMAGE_SIZE,
)
from src.database.db import get_session
from src.database import models as M
from src.utils.validation import sanitize_text
from src.utils.security import safe_filename


def _quality_assessment(img: Image.Image, file_size: int) -> list[str]:
    """Basic image quality checks. Returns list of warnings."""
    warnings = []
    w, h = img.size
    if w < 100 or h < 100:
        warnings.append(f"⚠️ Image is very small ({w}×{h}px). Minimum 224×224 recommended.")
    if file_size < 5_000:
        warnings.append("⚠️ File size is very small. Image may be low quality.")
    if file_size > MAX_UPLOAD_SIZE_MB * 1_024 * 1_024:
        warnings.append(f"⚠️ File exceeds {MAX_UPLOAD_SIZE_MB} MB limit.")
    if img.mode not in ("RGB", "RGBA"):
        warnings.append(f"⚠️ Unusual color mode ({img.mode}). RGB images are expected.")
    return warnings


def _save_uploaded_image(uploaded_file, patient_db_id: int, visit_id: int) -> M.ImageRecord | None:
    """Validate, save, and create a DB record for an uploaded image."""
    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        st.error(f"Unsupported file type: {ext}")
        return None

    file_bytes = uploaded_file.read()
    if len(file_bytes) > MAX_UPLOAD_SIZE_MB * 1_024 * 1_024:
        st.error(f"File too large ({len(file_bytes) / 1_048_576:.1f} MB). Limit is {MAX_UPLOAD_SIZE_MB} MB.")
        return None

    try:
        img = Image.open(uploaded_file)
        img.verify()
        uploaded_file.seek(0)
        img = Image.open(uploaded_file)
    except Exception:
        st.error("The uploaded file is not a valid image or is corrupted.")
        return None

    safe_name = safe_filename(uploaded_file.name)
    unique_name = f"{uuid.uuid4().hex[:12]}_{safe_name}"
    dest_dir = STORAGE_DIR / "uploads" / str(patient_db_id)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / unique_name

    uploaded_file.seek(0)
    with open(dest_path, "wb") as f:
        f.write(file_bytes)

    w, h = img.size
    record = M.ImageRecord(
        visit_id=visit_id,
        patient_id=patient_db_id,
        filename=unique_name,
        original_filename=uploaded_file.name,
        file_path=str(dest_path),
        file_size=len(file_bytes),
        mime_type=uploaded_file.type,
        width=w,
        height=h,
    )
    return record


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>🔬 New Skin Analysis</h2>"
        "<p>Upload skin images, record symptoms, and run AI analysis</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # ── Patient selector ────────────────────────────────────────────────
    try:
        session = get_session()
        patients = session.query(M.Patient).filter_by(is_active=True).order_by(M.Patient.name).all()
        session.close()
    except Exception as exc:
        st.error(f"Could not load patients: {exc}")
        return

    if not patients:
        st.warning("No patients registered. Please register a patient first.")
        return

    patient_options = {f"{p.patient_id} — {p.name}": p for p in patients}
    selected_label = st.selectbox("Select Patient", options=list(patient_options.keys()))
    selected_patient = patient_options[selected_label]
    st.session_state["current_patient_id"] = selected_patient.id

    # ── Image upload section ────────────────────────────────────────────
    st.subheader("📷 Upload Skin Images")
    st.markdown(
        """
        **Capture Guidelines:**
        - Use consistent, even lighting (avoid harsh shadows)
        - Photograph at arm's length, perpendicular to the skin
        - Include the full lesion with some surrounding normal skin
        - Avoid using flash if possible
        - Supported formats: **JPEG, JPG, PNG** (max 10 MB each)
        """
    )

    uploaded_files = st.file_uploader(
        "Upload one or more skin images",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
        key="skin_images",
    )

    if uploaded_files:
        cols = st.columns(min(len(uploaded_files), 4))
        for idx, uf in enumerate(uploaded_files):
            with cols[idx % len(cols)]:
                try:
                    uf.seek(0)
                    img = Image.open(uf)
                    st.image(img, caption=uf.name, use_container_width=True)
                    warnings = _quality_assessment(img, uf.size)
                    for w in warnings:
                        st.warning(w)
                    uf.seek(0)
                except Exception:
                    st.error(f"Cannot preview {uf.name}: file may be corrupted.")

    # ── Symptom input ───────────────────────────────────────────────────
    st.subheader("📝 Symptoms & Clinical Information")
    with st.form("symptom_form"):
        col1, col2 = st.columns(2)
        with col1:
            main_symptoms = st.text_area("Main Symptoms *", placeholder="Describe the primary symptoms…")
            itching = st.slider("Itching Severity (0 = none, 10 = extreme)", 0, 10, 0)
            pain = st.slider("Pain / Discomfort (0 = none, 10 = extreme)", 0, 10, 0)
            duration = st.number_input("Duration (number)", min_value=0, value=1)
            duration_unit = st.selectbox("Duration Unit", ["days", "weeks", "months", "years"])
        with col2:
            body_location = st.selectbox(
                "Body Location",
                [
                    "Face", "Scalp", "Neck", "Chest", "Back", "Abdomen",
                    "Upper Arms", "Forearms", "Hands", "Fingers",
                    "Upper Legs", "Lower Legs", "Feet", "Toes",
                    "Groin", "Underarms", "Other",
                ],
            )
            redness = st.checkbox("Redness present")
            swelling = st.checkbox("Swelling present")
            scaling = st.checkbox("Scaling / flaking")
            spread = st.checkbox("Spreading to other areas")
            history = st.text_area("Relevant History", placeholder="Previous skin conditions, family history…")
            current_treatment = st.text_input("Current / Previous Treatment", placeholder="Topical cream, oral meds…")

        clinical_notes = st.text_area("Free-text Clinical Notes", placeholder="Additional observations…")

        submitted = st.form_submit_button("🔬 Run Analysis", use_container_width=True)

    if submitted:
        if not main_symptoms or not main_symptoms.strip():
            st.error("Please describe the main symptoms before running analysis.")
            return
        if not uploaded_files:
            st.error("Please upload at least one skin image.")
            return

        with st.spinner("Processing…"):
            try:
                session = get_session()

                # Create visit
                visit = M.Visit(
                    patient_id=selected_patient.id,
                    visit_date=datetime.utcnow(),
                    visit_type="initial",
                    chief_complaint=sanitize_text(main_symptoms)[:200],
                )
                session.add(visit)
                session.flush()
                st.session_state["current_visit_id"] = visit.id

                # Save images
                image_records = []
                for uf in uploaded_files:
                    uf.seek(0)
                    rec = _save_uploaded_image(uf, selected_patient.id, visit.id)
                    if rec:
                        session.add(rec)
                        session.flush()
                        image_records.append(rec)

                # Save symptoms
                extracted = {
                    "redness": redness, "swelling": swelling,
                    "scaling": scaling, "spread": spread,
                }
                symptom = M.SymptomRecord(
                    visit_id=visit.id,
                    patient_id=selected_patient.id,
                    main_symptoms=sanitize_text(main_symptoms),
                    itching_severity=itching,
                    pain_level=pain,
                    duration=str(duration),
                    duration_unit=duration_unit,
                    body_location=body_location,
                    redness=redness,
                    swelling=swelling,
                    scaling=scaling,
                    spread=spread,
                    history=sanitize_text(history) if history else None,
                    current_treatment=sanitize_text(current_treatment) if current_treatment else None,
                    clinical_notes=sanitize_text(clinical_notes) if clinical_notes else None,
                    extracted_features=json.dumps(extracted),
                )
                session.add(symptom)

                # Attempt AI prediction
                prediction_made = False
                try:
                    from src.inference.prediction_pipeline import predict_image
                    if image_records:
                        result = predict_image(image_records[0].file_path)
                        if result:
                            pred = M.PredictionRun(
                                visit_id=visit.id,
                                image_id=image_records[0].id,
                                model_name=result.get("model_name", "unknown"),
                                model_version=result.get("model_version", "0.0"),
                                predicted_class=result.get("predicted_class"),
                                confidence_score=result.get("confidence"),
                                top_predictions=json.dumps(result.get("top_predictions", [])),
                                is_demo=result.get("is_demo", True),
                            )
                            session.add(pred)
                            prediction_made = True
                except ImportError:
                    pass
                except Exception:
                    pass

                # Fallback demo prediction
                if not prediction_made and DEMO_MODE:
                    import random
                    demo_class = random.choice(DISEASE_CLASSES)
                    demo_conf = round(random.uniform(0.3, 0.85), 4)
                    demo_top = [
                        {"class": demo_class, "confidence": demo_conf},
                        {"class": random.choice(DISEASE_CLASSES), "confidence": round(random.uniform(0.05, 0.3), 4)},
                        {"class": random.choice(DISEASE_CLASSES), "confidence": round(random.uniform(0.01, 0.15), 4)},
                    ]
                    pred = M.PredictionRun(
                        visit_id=visit.id,
                        image_id=image_records[0].id if image_records else None,
                        model_name="demo_random",
                        model_version="0.0.0",
                        predicted_class=demo_class,
                        confidence_score=demo_conf,
                        top_predictions=json.dumps(demo_top),
                        is_demo=True,
                    )
                    session.add(pred)

                audit = M.AuditEvent(
                    event_type="analysis_run",
                    entity_type="visit",
                    entity_id=str(visit.id),
                    user_identifier="app_user",
                    details={
                        "patient_id": selected_patient.patient_id,
                        "images": len(image_records),
                    },
                )
                session.add(audit)
                session.commit()
                session.close()

                st.success("✅ Analysis complete! Visit and results saved.")
                if not prediction_made and DEMO_MODE:
                    st.warning(
                        "⚠️ **DEMO PREDICTION**: No trained model is available. "
                        "The prediction shown is randomly generated and has **no clinical meaning**."
                    )
                elif not prediction_made:
                    st.info(
                        "ℹ️ No trained model is available for inference. "
                        "Train a model using the training scripts and place weights in the models/ directory."
                    )
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")
