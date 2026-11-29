"""Disease Progression page — Module 9: Longitudinal tracking and comparison."""
import streamlit as st
import pandas as pd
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
        "<h2>📈 Disease Progression Analysis</h2>"
        "<p>Longitudinal comparison of lesion images, symptoms, and visit timelines</p>"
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
        st.warning("No patients registered.")
        return

    patient_map = {f"{p.patient_id} — {p.name}": p for p in patients}
    selected_label = st.selectbox("Select Patient", options=list(patient_map.keys()), key="prog_patient")
    selected_patient = patient_map[selected_label]

    try:
        session = get_session()
        visits = (
            session.query(M.Visit)
            .filter_by(patient_id=selected_patient.id)
            .order_by(M.Visit.visit_date.asc())
            .all()
        )
        session.close()
    except Exception:
        visits = []

    if len(visits) < 2:
        st.info(
            f"ℹ️ Patient **{selected_patient.name}** has {len(visits)} recorded visit(s). "
            "At least **2 visits** are required for longitudinal disease progression analysis."
        )
        if DEMO_MODE:
            st.markdown("### 💡 Demo Mode Simulation")
            st.markdown("You can view a simulated 2-visit progression comparison below:")
            col_d1, col_d2 = st.columns(2)
            with col_d1:
                st.markdown("#### Visit #1 (Day 0 — Initial)")
                st.markdown("**Symptoms:** Itching 6/10, Redness present")
                st.markdown("**Diagnosis:** Eczema (Conf: 78%)")
            with col_d2:
                st.markdown("#### Visit #2 (Day 30 — Follow-up)")
                st.markdown("**Symptoms:** Itching 2/10, Redness reduced")
                st.markdown("**Status:** Improved (Treatment response: Positive)")
        return

    st.subheader(f"📅 Visit Timeline for {selected_patient.name}")
    visit_options = {f"Visit #{v.id} — {v.visit_date.strftime('%Y-%m-%d') if v.visit_date else 'N/A'} ({v.visit_type})": v for v in visits}

    col_v1, col_v2 = st.columns(2)
    with col_v1:
        prev_label = st.selectbox("Previous Visit", options=list(visit_options.keys()), index=0)
    with col_v2:
        curr_label = st.selectbox("Current Visit", options=list(visit_options.keys()), index=min(1, len(visit_options) - 1))

    prev_visit = visit_options[prev_label]
    curr_visit = visit_options[curr_label]

    st.markdown("---")
    st.warning(
        "⚠️ **Clinical Warning:** Comparing images across visits can be distorted by differences in "
        "camera angle, lighting, distance, and focus. Ensure standardized photography protocols for accurate comparison."
    )

    # Fetch images & symptoms for both visits
    try:
        session = get_session()
        prev_imgs = session.query(M.ImageRecord).filter_by(visit_id=prev_visit.id).all()
        curr_imgs = session.query(M.ImageRecord).filter_by(visit_id=curr_visit.id).all()
        prev_sym = session.query(M.SymptomRecord).filter_by(visit_id=prev_visit.id).first()
        curr_sym = session.query(M.SymptomRecord).filter_by(visit_id=curr_visit.id).first()
        session.close()
    except Exception:
        prev_imgs = curr_imgs = []
        prev_sym = curr_sym = None

    col_img_prev, col_img_curr = st.columns(2)
    with col_img_prev:
        st.markdown(f"#### Previous: {prev_visit.visit_date.strftime('%Y-%m-%d') if prev_visit.visit_date else 'N/A'}")
        if prev_imgs and Path(prev_imgs[0].file_path).exists():
            st.image(prev_imgs[0].file_path, use_container_width=True)
        else:
            st.info("No image available for previous visit.")
        if prev_sym:
            st.markdown(f"**Symptoms:** {prev_sym.main_symptoms}")
            st.markdown(f"**Itching:** {prev_sym.itching_severity}/10 | **Pain:** {prev_sym.pain_level}/10")

    with col_img_curr:
        st.markdown(f"#### Current: {curr_visit.visit_date.strftime('%Y-%m-%d') if curr_visit.visit_date else 'N/A'}")
        if curr_imgs and Path(curr_imgs[0].file_path).exists():
            st.image(curr_imgs[0].file_path, use_container_width=True)
        else:
            st.info("No image available for current visit.")
        if curr_sym:
            st.markdown(f"**Symptoms:** {curr_sym.main_symptoms}")
            st.markdown(f"**Itching:** {curr_sym.itching_severity}/10 | **Pain:** {curr_sym.pain_level}/10")
