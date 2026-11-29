"""AI Results page — Module 7 & 6: Multimodal AI Predictions and Classifications."""
import streamlit as st
import json
import pandas as pd
import plotly.express as px
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DEMO_MODE, DISEASE_CLASSES
from src.database.db import get_session
from src.database import models as M


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>cpu-fill Multimodal AI Results</h2>"
        "<p>View disease classification predictions, confidence scores, and model metadata</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    try:
        session = get_session()
        patients = session.query(M.Patient).filter_by(is_active=True).all()
        session.close()
    except Exception as exc:
        st.error(f"Database error: {exc}")
        return

    if not patients:
        st.warning("No patients found. Register a patient and run an analysis first.")
        return

    patient_map = {f"{p.patient_id} — {p.name}": p for p in patients}
    selected_label = st.selectbox("Select Patient", options=list(patient_map.keys()), key="res_patient")
    selected_patient = patient_map[selected_label]

    try:
        session = get_session()
        visits = (
            session.query(M.Visit)
            .filter_by(patient_id=selected_patient.id)
            .order_by(M.Visit.visit_date.desc())
            .all()
        )
        session.close()
    except Exception as exc:
        st.error(f"Error loading visits: {exc}")
        return

    if not visits:
        st.info("No visits found for this patient.")
        return

    visit_map = {f"Visit #{v.id} ({v.visit_date.strftime('%Y-%m-%d %H:%M') if v.visit_date else 'N/A'})": v for v in visits}
    selected_visit_label = st.selectbox("Select Visit", options=list(visit_map.keys()), key="res_visit")
    selected_visit = visit_map[selected_visit_label]

    # Fetch prediction runs and images for visit
    try:
        session = get_session()
        predictions = (
            session.query(M.PredictionRun)
            .filter_by(visit_id=selected_visit.id)
            .order_by(M.PredictionRun.created_at.desc())
            .all()
        )
        images = (
            session.query(M.ImageRecord)
            .filter_by(visit_id=selected_visit.id)
            .all()
        )
        symptoms = (
            session.query(M.SymptomRecord)
            .filter_by(visit_id=selected_visit.id)
            .first()
        )
        session.close()
    except Exception as exc:
        st.error(f"Error loading prediction results: {exc}")
        return

    # Display uploaded images
    if images:
        st.subheader("📷 Associated Images")
        cols = st.columns(min(len(images), 4))
        for idx, img_rec in enumerate(images):
            with cols[idx % len(cols)]:
                if Path(img_rec.file_path).exists():
                    st.image(img_rec.file_path, caption=img_rec.original_filename, use_container_width=True)
                else:
                    st.warning("Image file not found on disk.")

    # Display symptoms summary
    if symptoms:
        with st.expander("📋 Reported Symptoms Summary"):
            st.markdown(f"**Chief Complaint / Main Symptoms:** {symptoms.main_symptoms}")
            sc1, sc2, sc3 = st.columns(3)
            with sc1:
                st.markdown(f"**Itching:** {symptoms.itching_severity}/10")
                st.markdown(f"**Pain:** {symptoms.pain_level}/10")
            with sc2:
                st.markdown(f"**Duration:** {symptoms.duration} {symptoms.duration_unit}")
                st.markdown(f"**Location:** {symptoms.body_location}")
            with sc3:
                features = []
                if symptoms.redness: features.append("Redness")
                if symptoms.swelling: features.append("Swelling")
                if symptoms.scaling: features.append("Scaling")
                if symptoms.spread: features.append("Spreading")
                st.markdown(f"**Clinical Features:** {', '.join(features) if features else 'None reported'}")

    st.markdown("---")
    st.subheader("🤖 AI Classification Results")

    if predictions:
        pred = predictions[0]
        if pred.is_demo:
            st.markdown('<span class="badge badge-demo">⚠️ DEMO PREDICTION — Not clinical output</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="badge badge-success">✓ MODEL INFERENCE</span>', unsafe_allow_html=True)

        col_res1, col_res2 = st.columns([1, 2])
        with col_res1:
            st.markdown(f"### Predicted Class")
            st.markdown(f"## **{pred.predicted_class or 'Unknown'}**")
            st.markdown(f"**Confidence:** `{(pred.confidence_score or 0) * 100:.1f}%`")
            st.markdown(f"**Model:** `{pred.model_name}` (v{pred.model_version})")
            st.markdown(f"**Timestamp:** `{pred.created_at}`")

        with col_res2:
            st.markdown("#### 📊 Top Predictions")
            try:
                top_preds = json.loads(pred.top_predictions) if pred.top_predictions else []
                if top_preds:
                    df_top = pd.DataFrame(top_preds)
                    fig = px.bar(
                        df_top,
                        x="confidence",
                        y="class",
                        orientation="h",
                        color="confidence",
                        color_continuous_scale="Teal",
                        labels={"confidence": "Confidence Score", "class": "Disease Class"},
                    )
                    fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=250, yaxis={"categoryorder": "total ascending"})
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No top predictions breakdown available.")
            except Exception:
                st.info("Could not parse top predictions.")

        # Result interpretation
        with st.expander("ℹ️ Result Interpretation & Uncertainty"):
            st.markdown(
                """
                - **Confidence Score:** Represents the model's softmax probability for the top predicted class.
                - **Uncertainty Analysis:** High confidence does not guarantee clinical accuracy. Differential diagnoses should always be considered by a qualified dermatologist.
                - **Multimodal Fusion:** Combines visual lesion patterns with reported symptoms (itching, pain, duration, body location) to refine classification.
                """
            )
    else:
        st.info("No AI prediction runs found for this visit. Go to **New Skin Analysis** to run an analysis.")
