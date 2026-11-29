"""Settings and Data Management page — Module 14 & general settings."""
import streamlit as st
import shutil
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DB_PATH, STORAGE_DIR, DEMO_MODE, VERSION


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>gear-fill Settings & Data Management</h2>"
        "<p>Configure environment, manage database records, generate demo data, and backup storage</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    st.subheader("⚙️ System Status & Configuration")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Application Version:** `{VERSION}`")
        st.markdown(f"**Database Path:** `{DB_PATH}`")
        st.markdown(f"**Storage Directory:** `{STORAGE_DIR}`")
    with col2:
        st.markdown(f"**Demo Mode:** `{'Enabled' if DEMO_MODE else 'Disabled'}`")
        db_size_kb = DB_PATH.stat().st_size / 1024 if DB_PATH.exists() else 0
        st.markdown(f"**Database Size:** `{db_size_kb:.1f} KB`")

    st.markdown("---")
    st.subheader("🎲 Synthetic Demo Data Generation")
    st.markdown("Populate the database with realistic sample patients, visits, symptoms, and follow-up records for testing.")

    if st.button("🚀 Generate Demo Records", use_container_width=True):
        try:
            from scripts.generate_demo_data import generate_demo_patients
            generate_demo_patients()
            st.success("✅ Demo records generated successfully! Check Dashboard and Patient Management.")
        except Exception as exc:
            st.error(f"Failed to generate demo data: {exc}")

    st.markdown("---")
    st.subheader("💾 Database Backup")
    if st.button("📥 Download SQLite Database Backup", use_container_width=True):
        if DB_PATH.exists():
            with open(DB_PATH, "rb") as f:
                db_bytes = f.read()
            st.download_button(
                "⬇️ Click to Download dermafusion.db",
                data=db_bytes,
                file_name="dermafusion_backup.db",
                mime="application/octet-stream",
            )
        else:
            st.warning("Database file not found.")

    st.markdown("---")
    st.subheader("🔒 Privacy & Security Policy")
    st.markdown(
        """
        - **Local Storage:** All patient records, images, and visits are stored locally in SQLite (`dermafusion.db`) and local storage directories.
        - **No Automatic Retraining:** Patient records and clinician feedback are **never** used for automatic model retraining.
        - **Data Deletion:** You can delete patient records securely from the Patient Management page.
        - **Compliance:** This prototype is designed for research and educational decision support. Production deployment requires HIPAA/GDPR compliance reviews, end-to-end encryption, and role-based access control (RBAC).
        """
    )
