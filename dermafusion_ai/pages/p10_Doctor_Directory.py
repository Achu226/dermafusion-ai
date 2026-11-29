"""Doctor Directory page — Module 12."""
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

# Synthetic demo dermatologists
_DEMO_DOCTORS = [
    {"name": "Dr. A. Sundaram, MD", "specialty": "Medical & Pediatric Dermatology", "city": "Chennai", "clinic": "Apollo Skin Clinic, Greams Road", "phone": "+91 44 2829 0200"},
    {"name": "Dr. Priya Raman, DNB", "specialty": "Dermatopathology & Laser Surgery", "city": "Bengaluru", "clinic": "Manipal Advanced Dermatology, HAL Old Airport Rd", "phone": "+91 80 2502 4444"},
    {"name": "Dr. Rajesh Kumar, MD", "specialty": "Clinical Dermatology", "city": "Mumbai", "clinic": "Lilavati Skin Care Centre, Bandra West", "phone": "+91 22 2675 1000"},
    {"name": "Dr. Ananya Sharma, DVD", "specialty": "Cosmetic & General Dermatology", "city": "New Delhi", "clinic": "Max Superspecialty Skin Clinic, Saket", "phone": "+91 11 2651 5050"},
    {"name": "Dr. Karthik Swaminathan, MD", "specialty": "Psoriasis & Eczema Specialist", "city": "Coimbatore", "clinic": "Ganga Medical Centre, Ramnagar", "phone": "+91 422 248 5000"},
]


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>geo-alt-fill Dermatologist Directory & Referral</h2>"
        "<p>Find dermatologists, request appointments, and share clinical summaries</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown('<span class="badge badge-demo">⚠️ DEMO DATA</span> — Doctor listings are synthetic demonstrations for prototyping.', unsafe_allow_html=True)

    # Search & filters
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        city_filter = st.selectbox("Filter by City", ["All Cities", "Chennai", "Bengaluru", "Mumbai", "New Delhi", "Coimbatore"])
    with col_f2:
        search_term = st.text_input("🔍 Search Doctor Name or Specialty", placeholder="e.g. Sundaram, Psoriasis…")

    filtered_docs = _DEMO_DOCTORS
    if city_filter != "All Cities":
        filtered_docs = [d for d in filtered_docs if d["city"] == city_filter]
    if search_term and search_term.strip():
        term = search_term.strip().lower()
        filtered_docs = [d for d in filtered_docs if term in d["name"].lower() or term in d["specialty'].lower() or term in d["city"].lower()]

    st.markdown("---")
    st.subheader(f"👨‍⚕️ Available Dermatologists ({len(filtered_docs)})")

    selected_doc_name = None
    for doc in filtered_docs:
        with st.container():
            st.markdown(
                f"""
                <div class='info-card'>
                    <h4>{doc['name']}</h4>
                    <p style='margin:0; color:#1B6B93; font-weight:600;'>{doc['specialty']}</p>
                    <p style='margin:0.2rem 0; color:#555;'>📍 {doc['clinic']} ({doc['city']})</p>
                    <p style='margin:0; color:#777; font-size:0.85rem;'>📞 {doc['phone']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Appointment request form
    st.markdown("---")
    st.subheader("📅 Request Consultation / Appointment")

    try:
        session = get_session()
        patients = session.query(M.Patient).filter_by(is_active=True).all()
        session.close()
    except Exception:
        patients = []

    if not patients:
        st.warning("Please register a patient before requesting an appointment.")
        return

    patient_opts = {f"{p.patient_id} — {p.name}": p for p in patients}

    with st.form("appointment_form"):
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            sel_pat_label = st.selectbox("Select Patient", options=list(patient_opts.keys()))
            chosen_doc = st.selectbox("Select Doctor", options=[d["name"] for d in _DEMO_DOCTORS])
            pref_date = st.date_input("Preferred Date", value=datetime.utcnow())
        with col_p2:
            pref_time = st.selectbox("Preferred Time Slot", ["Morning (9 AM - 12 PM)", "Afternoon (1 PM - 4 PM)", "Evening (4 PM - 7 PM)"])
            reason = st.text_input("Reason for Consultation", value="AI Dermatology Decision Support Follow-up")
            contact = st.text_input("Contact Phone / Email", placeholder="patient@example.com")

        submitted = st.form_submit_button("📅 Submit Appointment Request", use_container_width=True)

        if submitted:
            pat = patient_opts[sel_pat_label]
            doc_obj = next((d for d in _DEMO_DOCTORS if d["name"] == chosen_doc), _DEMO_DOCTORS[0])
            try:
                session = get_session()
                app_req = M.AppointmentRequest(
                    patient_id=pat.id,
                    doctor_name=chosen_doc,
                    doctor_specialty=doc_obj["specialty"],
                    clinic_name=doc_obj["clinic"],
                    preferred_date=datetime.combine(pref_date, datetime.min.time()),
                    preferred_time=pref_time,
                    reason=sanitize_text(reason),
                    status="pending",
                    contact_info=sanitize_text(contact),
                )
                session.add(app_req)
                session.commit()
                session.close()
                st.success(f"✅ Appointment request submitted to **{chosen_doc}** and saved locally.")
            except Exception as exc:
                st.error(f"Failed to submit request: {exc}")
