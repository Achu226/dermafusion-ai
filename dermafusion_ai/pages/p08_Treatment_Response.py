"""Treatment Response Tracking page — Module 10."""
import streamlit as st
import pandas as pd
from datetime import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DEMO_MODE
from src.database.db import get_session
from src.database import models as M
from src.utils.validation import sanitize_text


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>clipboard2-pulse-fill Treatment Response Tracking</h2>"
        "<p>Longitudinal monitoring of treatment effectiveness and symptom change</p>"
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
    selected_label = st.selectbox("Select Patient", options=list(patient_map.keys()), key="tr_patient")
    selected_patient = patient_map[selected_label]

    tab_record, tab_history = st.tabs(["📝 Record Follow-up", "📊 Response History"])

    with tab_record:
        st.subheader("📋 New Follow-up Observation")
        with st.form("followup_form"):
            col1, col2 = st.columns(2)
            with col1:
                obs_date = st.date_input("Observation Date", value=datetime.utcnow())
                symptoms_text = st.text_area("Current Symptoms Update", placeholder="Describe symptom changes…")
                lesion_size = st.number_input("Lesion Size (mm, optional)", min_value=0.0, value=0.0, step=0.5)
            with col2:
                response_category = st.selectbox(
                    "Response Category (Heuristic)",
                    ["improved", "stable", "worsened", "indeterminate"],
                )
                clinician_assessment = st.selectbox(
                    "Clinician Assessment",
                    ["Pending Review", "Positive Response", "No Significant Change", "Condition Worsened"],
                )
                notes = st.text_area("Clinician / Patient Notes", placeholder="Treatment adherence, side effects…")

            submitted = st.form_submit_button("✅ Save Follow-up Record", use_container_width=True)

            if submitted:
                try:
                    session = get_session()
                    # Find latest visit or create new visit for followup
                    visit = M.Visit(
                        patient_id=selected_patient.id,
                        visit_date=datetime.utcnow(),
                        visit_type="followup",
                        chief_complaint=sanitize_text(symptoms_text)[:200],
                    )
                    session.add(visit)
                    session.flush()

                    followup = M.FollowUpObservation(
                        visit_id=visit.id,
                        patient_id=selected_patient.id,
                        observation_date=datetime.combine(obs_date, datetime.min.time()),
                        symptoms_text=sanitize_text(symptoms_text),
                        lesion_size_mm=lesion_size if lesion_size > 0 else None,
                        response_category=response_category,
                        response_score=0.8 if response_category == "improved" else (0.5 if response_category == "stable" else 0.2),
                        score_formula="prototype_heuristic_v1",
                        clinician_assessment=clinician_assessment,
                        notes=sanitize_text(notes) if notes else None,
                    )
                    session.add(followup)
                    session.commit()
                    session.close()
                    st.success("✅ Follow-up record saved successfully.")
                except Exception as exc:
                    st.error(f"Failed to save follow-up: {exc}")

    with tab_history:
        st.subheader("📊 Treatment Response Timeline")
        try:
            session = get_session()
            followups = (
                session.query(M.FollowUpObservation)
                .filter_by(patient_id=selected_patient.id)
                .order_by(M.FollowUpObservation.observation_date.asc())
                .all()
            )
            session.close()
        except Exception:
            followups = []

        if followups:
            rows = []
            for f in followups:
                rows.append({
                    "Date": f.observation_date.strftime("%Y-%m-%d") if f.observation_date else "—",
                    "Symptoms": f.symptoms_text or "—",
                    "Status": f.response_category or "—",
                    "Score": f.response_score or "—",
                    "Assessment": f.clinician_assessment or "—",
                    "Notes": f.notes or "—",
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("No follow-up observations recorded for this patient yet.")

        with st.expander("ℹ️ Response Scoring Methodology"):
            st.markdown(
                "**Prototype Heuristic Score:** Treatment response is categorized based on "
                "user-reported symptom changes, lesion measurements, and clinician assessment. "
                "This score is for **research prototype evaluation only** and must not be used "
                "to make clinical dosage or medication changes."
            )
