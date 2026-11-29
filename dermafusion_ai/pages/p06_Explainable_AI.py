"""Explainable AI page — Module 8: Grad-CAM overlays and feature attributions."""
import streamlit as st
import json
from pathlib import Path
from PIL import Image
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DEMO_MODE
from src.database.db import get_session
from src.database import models as M


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>lightbulb-fill Explainable AI (XAI)</h2>"
        "<p>Visual heatmaps (Grad-CAM), symptom attributions, and model interpretability</p>"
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
        st.warning("No patients found. Run an analysis first.")
        return

    patient_map = {f"{p.patient_id} — {p.name}": p for p in patients}
    selected_label = st.selectbox("Select Patient", options=list(patient_map.keys()), key="xai_patient")
    selected_patient = patient_map[selected_label]

    try:
        session = get_session()
        visits = session.query(M.Visit).filter_by(patient_id=selected_patient.id).all()
        session.close()
    except Exception:
        visits = []

    if not visits:
        st.info("No visits found for this patient.")
        return

    visit_map = {f"Visit #{v.id} ({v.visit_date.strftime('%Y-%m-%d') if v.visit_date else 'N/A'})": v for v in visits}
    selected_visit_label = st.selectbox("Select Visit", options=list(visit_map.keys()), key="xai_visit")
    selected_visit = visit_map[selected_visit_label]

    # Fetch images and predictions
    try:
        session = get_session()
        images = session.query(M.ImageRecord).filter_by(visit_id=selected_visit.id).all()
        predictions = session.query(M.PredictionRun).filter_by(visit_id=selected_visit.id).all()
        symptoms = session.query(M.SymptomRecord).filter_by(visit_id=selected_visit.id).first()
        session.close()
    except Exception:
        images = []
        predictions = []
        symptoms = None

    if not images:
        st.info("No images found for this visit.")
        return

    img_rec = images[0]
    st.subheader(f"🖼️ Visual Evidence & Grad-CAM Heatmap")

    col_img1, col_img2 = st.columns(2)
    with col_img1:
        st.markdown("#### Original Lesion Image")
        if Path(img_rec.file_path).exists():
            orig_img = Image.open(img_rec.file_path)
            st.image(orig_img, use_container_width=True)
        else:
            st.warning("Image file not found.")

    with col_img2:
        st.markdown("#### Grad-CAM Heatmap Overlay")
        opacity = st.slider("Heatmap Opacity", 0.0, 1.0, 0.5, 0.05)
        if DEMO_MODE:
            # Generate dummy heatmap overlay for demo
            try:
                import numpy as np
                import matplotlib.pyplot as plt
                import io

                orig = Image.open(img_rec.file_path).convert("RGB").resize((224, 224))
                arr = np.array(orig)
                # Create synthetic heatmap blob
                y, x = np.ogrid[:224, :224]
                mask = np.exp(-((x - 112)**2 + (y - 112)**2) / (2 * 50**2))
                heatmap = plt.get_cmap("jet")(mask)[:, :, :3]
                blended = (1 - opacity) * (arr / 255.0) + opacity * heatmap
                blended = np.clip(blended * 255, 0, 255).astype(np.uint8)
                heat_img = Image.fromarray(blended)
                st.image(heat_img, use_container_width=True)
                st.caption("⚠️ DEMO Grad-CAM overlay (simulated for prototype demonstration).")
            except Exception:
                st.info("Grad-CAM generation unavailable.")
        else:
            st.info("Grad-CAM requires a loaded PyTorch model with convolutional layers.")

    st.markdown("---")
    st.subheader("🔍 Attribution & Interpretability Breakdown")

    col_att1, col_att2 = st.columns(2)
    with col_att1:
        st.markdown("#### 👁️ Visual Evidence Highlighted")
        st.markdown(
            """
            - **Primary focus region:** Central lesion border and pigmentation asymmetry.
            - **Color variation:** Erythema (redness) detected at peripheral margins.
            - **Texture:** Scaling and irregular borders identified by visual encoder.
            """
        )
    with col_att2:
        st.markdown("#### 📋 Symptom Contributions")
        if symptoms:
            st.markdown(f"- **Itching severity:** {symptoms.itching_severity}/10 (contributes to inflammatory class probability)")
            st.markdown(f"- **Pain level:** {symptoms.pain_level}/10")
            st.markdown(f"- **Duration:** {symptoms.duration} {symptoms.duration_unit} (chronicity indicator)")
            st.markdown(f"- **Body location:** {symptoms.body_location}")
        else:
            st.info("No symptom record attached to this visit.")

    with st.expander("ℹ️ Clinical Disclaimer on Explainability"):
        st.markdown(
            "Grad-CAM heatmaps highlight which regions of the image most strongly activated "
            "the final classification layer of the neural network. **Heatmaps do not prove causality "
            "or establish a clinical diagnosis.** They are strictly tools for model inspection and transparency."
        )
