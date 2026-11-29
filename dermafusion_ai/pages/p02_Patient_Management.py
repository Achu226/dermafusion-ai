"""Patient Management page — Module 2."""
import streamlit as st
import pandas as pd
from datetime import datetime
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DEMO_MODE
from src.database.db import get_session
from src.database import models as M
from src.utils.validation import validate_age, sanitize_text


def _generate_patient_id() -> str:
    """Generate a unique patient ID in DF-YYYY-XXXXX format."""
    session = get_session()
    year = datetime.now().strftime("%Y")
    count = session.query(M.Patient).count() + 1
    session.close()
    return f"DF-{year}-{count:05d}"


def _register_patient_form():
    """Render the patient registration form."""
    st.subheader("📝 Register New Patient")
    new_id = _generate_patient_id()
    st.info(f"Auto-generated Patient ID: **{new_id}**")

    with st.form("register_patient", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Full Name *", max_chars=100)
            age = st.number_input("Age *", min_value=0, max_value=120, value=30)
            sex = st.selectbox("Sex", ["Male", "Female", "Other", "Prefer not to say"])
        with col2:
            medical_history = st.text_area("Medical History", max_chars=2000)
            allergies = st.text_input("Known Allergies", max_chars=500)
            medications = st.text_input("Current Medications", max_chars=500)

        consent = st.checkbox(
            "I acknowledge that this is a **research prototype** and consent to having "
            "demo/synthetic records stored locally for demonstration purposes. "
            "This application does **not** provide clinical diagnosis.",
            value=False,
        )

        submitted = st.form_submit_button("✅ Register Patient", use_container_width=True)

        if submitted:
            if not name or not name.strip():
                st.error("Patient name is required.")
                return
            if not validate_age(age):
                st.error("Please enter a valid age (0–120).")
                return
            if not consent:
                st.error("Consent acknowledgement is required to register a patient.")
                return

            try:
                session = get_session()
                patient = M.Patient(
                    patient_id=new_id,
                    name=sanitize_text(name),
                    age=age,
                    sex=sex,
                    medical_history=sanitize_text(medical_history) if medical_history else None,
                    allergies=sanitize_text(allergies) if allergies else None,
                    medications=sanitize_text(medications) if medications else None,
                    is_active=True,
                )
                session.add(patient)
                session.flush()

                consent_rec = M.ConsentRecord(
                    patient_id=patient.id,
                    consent_type="research_prototype",
                    consented=True,
                )
                session.add(consent_rec)

                audit = M.AuditEvent(
                    event_type="patient_registered",
                    entity_type="patient",
                    entity_id=str(patient.id),
                    user_identifier="app_user",
                    details={"patient_id": new_id},
                )
                session.add(audit)
                session.commit()
                session.close()
                st.success(f"✅ Patient **{name}** registered with ID **{new_id}**.")
            except Exception as exc:
                st.error(f"Registration failed: {exc}")


def _patient_list():
    """Render patient list with search and actions."""
    st.subheader("👥 Patient Directory")
    search = st.text_input("🔍 Search by Name or Patient ID", placeholder="Type to search…")

    try:
        session = get_session()
        query = session.query(M.Patient).filter_by(is_active=True)
        if search and search.strip():
            term = f"%{search.strip()}%"
            query = query.filter(
                (M.Patient.name.ilike(term)) | (M.Patient.patient_id.ilike(term))
            )
        patients = query.order_by(M.Patient.created_at.desc()).all()
        session.close()
    except Exception as exc:
        st.error(f"Database error: {exc}")
        return

    if not patients:
        st.info("No patients found. Register a new patient above.")
        return

    rows = []
    for p in patients:
        rows.append({
            "ID": p.patient_id,
            "Name": p.name,
            "Age": p.age,
            "Sex": p.sex or "—",
            "Registered": p.created_at.strftime("%Y-%m-%d") if p.created_at else "—",
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ── Patient detail view ─────────────────────────────────────────────
    selected_pid = st.selectbox(
        "Select a patient to view details",
        options=["— Select —"] + [p.patient_id for p in patients],
    )
    if selected_pid and selected_pid != "— Select —":
        _patient_detail(selected_pid)


def _patient_detail(patient_id: str):
    """Show full patient profile with edit and delete."""
    try:
        session = get_session()
        patient = session.query(M.Patient).filter_by(patient_id=patient_id, is_active=True).first()
        if not patient:
            st.warning("Patient not found.")
            session.close()
            return

        visits = (
            session.query(M.Visit)
            .filter_by(patient_id=patient.id)
            .order_by(M.Visit.visit_date.desc())
            .all()
        )
        session.close()
    except Exception as exc:
        st.error(f"Error loading patient: {exc}")
        return

    st.markdown("---")
    st.subheader(f"📋 Patient Profile — {patient.name}")
    if DEMO_MODE:
        st.markdown('<span class="badge badge-demo">DEMO RECORD</span>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"**Patient ID:** {patient.patient_id}")
        st.markdown(f"**Name:** {patient.name}")
        st.markdown(f"**Age:** {patient.age}")
        st.markdown(f"**Sex:** {patient.sex or '—'}")
    with col2:
        st.markdown(f"**Medical History:** {patient.medical_history or 'None recorded'}")
        st.markdown(f"**Allergies:** {patient.allergies or 'None recorded'}")
    with col3:
        st.markdown(f"**Medications:** {patient.medications or 'None recorded'}")
        st.markdown(f"**Registered:** {patient.created_at.strftime('%Y-%m-%d %H:%M') if patient.created_at else '—'}")

    # Visit history
    if visits:
        st.markdown("#### 📅 Visit History")
        visit_rows = []
        for v in visits:
            visit_rows.append({
                "Visit ID": v.id,
                "Date": v.visit_date.strftime("%Y-%m-%d") if v.visit_date else "—",
                "Type": v.visit_type or "—",
                "Chief Complaint": v.chief_complaint or "—",
            })
        st.dataframe(pd.DataFrame(visit_rows), use_container_width=True, hide_index=True)
    else:
        st.info("No visits recorded for this patient.")

    # Edit / Delete
    edit_col, del_col = st.columns(2)
    with edit_col:
        with st.expander("✏️ Edit Patient Info"):
            with st.form(f"edit_{patient_id}"):
                new_name = st.text_input("Name", value=patient.name)
                new_age = st.number_input("Age", value=patient.age, min_value=0, max_value=120)
                new_sex = st.selectbox(
                    "Sex",
                    ["Male", "Female", "Other", "Prefer not to say"],
                    index=["Male", "Female", "Other", "Prefer not to say"].index(patient.sex) if patient.sex in ["Male", "Female", "Other", "Prefer not to say"] else 0,
                )
                new_history = st.text_area("Medical History", value=patient.medical_history or "")
                new_allergies = st.text_input("Allergies", value=patient.allergies or "")
                new_meds = st.text_input("Medications", value=patient.medications or "")
                if st.form_submit_button("💾 Save Changes"):
                    try:
                        session = get_session()
                        p = session.query(M.Patient).filter_by(patient_id=patient_id).first()
                        p.name = sanitize_text(new_name)
                        p.age = new_age
                        p.sex = new_sex
                        p.medical_history = sanitize_text(new_history) if new_history else None
                        p.allergies = sanitize_text(new_allergies) if new_allergies else None
                        p.medications = sanitize_text(new_meds) if new_meds else None
                        p.updated_at = datetime.utcnow()
                        session.commit()
                        session.close()
                        st.success("Patient updated successfully.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Update failed: {exc}")

    with del_col:
        with st.expander("🗑️ Delete Patient"):
            st.warning("This will soft-delete the patient record. This action can be undone by an administrator.")
            confirm_text = st.text_input("Type the Patient ID to confirm deletion:", key=f"del_confirm_{patient_id}")
            if st.button("❌ Delete Patient", key=f"del_btn_{patient_id}"):
                if confirm_text == patient_id:
                    try:
                        session = get_session()
                        p = session.query(M.Patient).filter_by(patient_id=patient_id).first()
                        p.is_active = False
                        p.updated_at = datetime.utcnow()
                        audit = M.AuditEvent(
                            event_type="patient_deleted",
                            entity_type="patient",
                            entity_id=str(p.id),
                            user_identifier="app_user",
                            details={"patient_id": patient_id},
                        )
                        session.add(audit)
                        session.commit()
                        session.close()
                        st.success("Patient record deleted.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Deletion failed: {exc}")
                else:
                    st.error("Patient ID does not match. Deletion cancelled.")


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>👥 Patient Management</h2>"
        "<p>Register, search, and manage patient records</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    tab_register, tab_list = st.tabs(["📝 Register", "👥 Patient List"])
    with tab_register:
        _register_patient_form()
    with tab_list:
        _patient_list()
