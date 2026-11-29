"""Dashboard page — Module 1: Home Dashboard."""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DEMO_MODE
from src.database.db import get_session
from src.database import models as M


def _metric_card(label: str, value, icon: str = "📊", delta: str | None = None) -> str:
    delta_html = f"<div style='font-size:0.8rem;color:#28a745;'>↑ {delta}</div>" if delta else ""
    return (
        f'<div class="metric-card">'
        f'<div style="font-size:1.4rem;">{icon}</div>'
        f'<div class="metric-value">{value}</div>'
        f'<div class="metric-label">{label}</div>'
        f"{delta_html}</div>"
    )


def render_page():
    st.markdown(
        '<div class="page-header">'
        "<h2>📊 Dashboard</h2>"
        "<p>Overview of patients, analyses, and treatment tracking</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # ── Fetch counts ────────────────────────────────────────────────────
    try:
        session = get_session()
        total_patients = session.query(M.Patient).filter_by(is_active=True).count()
        total_analyses = session.query(M.PredictionRun).count()
        total_followups = session.query(M.FollowUpObservation).count()
        pending_reviews = (
            session.query(M.FollowUpObservation)
            .filter_by(clinician_assessment=None)
            .count()
        )
        session.close()
    except Exception as exc:
        st.error(f"Database error: {exc}")
        total_patients = total_analyses = total_followups = pending_reviews = 0

    # ── Metric cards ────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(_metric_card("Total Patients", total_patients, "👥"), unsafe_allow_html=True)
    with c2:
        st.markdown(_metric_card("Total Analyses", total_analyses, "🔬"), unsafe_allow_html=True)
    with c3:
        st.markdown(_metric_card("Follow-ups", total_followups, "📋"), unsafe_allow_html=True)
    with c4:
        st.markdown(_metric_card("Pending Reviews", pending_reviews, "⏳"), unsafe_allow_html=True)

    if DEMO_MODE:
        st.info("ℹ️ Metrics reflect **demo/synthetic** records. Generate demo data from the Settings page.")

    # ── Charts row ──────────────────────────────────────────────────────
    chart_left, chart_right = st.columns(2)

    with chart_left:
        st.subheader("🧬 Disease Distribution")
        try:
            session = get_session()
            preds = (
                session.query(M.PredictionRun.predicted_class, M.PredictionRun.id)
                .all()
            )
            session.close()
            if preds:
                df = pd.DataFrame(preds, columns=["Disease", "count"])
                df = df.groupby("Disease").count().reset_index()
                fig = px.pie(
                    df,
                    names="Disease",
                    values="count",
                    color_discrete_sequence=px.colors.qualitative.Pastel,
                    hole=0.4,
                )
                fig.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320)
                st.plotly_chart(fig, use_container_width=True)
                if DEMO_MODE:
                    st.caption("⚠️ Based on demo predictions — not clinical data.")
            else:
                st.info("No prediction data yet. Run a skin analysis to populate this chart.")
        except Exception as exc:
            st.warning(f"Could not load disease distribution: {exc}")

    with chart_right:
        st.subheader("📈 Treatment Response Trend")
        try:
            session = get_session()
            followups = (
                session.query(
                    M.FollowUpObservation.observation_date,
                    M.FollowUpObservation.response_category,
                )
                .order_by(M.FollowUpObservation.observation_date)
                .all()
            )
            session.close()
            if followups:
                df = pd.DataFrame(followups, columns=["Date", "Response"])
                df["Date"] = pd.to_datetime(df["Date"])
                count_df = df.groupby([df["Date"].dt.strftime("%Y-%m"), "Response"]).size().reset_index(name="Count")
                count_df.rename(columns={count_df.columns[0]: "Month"}, inplace=True)
                fig = px.line(
                    count_df,
                    x="Month",
                    y="Count",
                    color="Response",
                    markers=True,
                    color_discrete_map={
                        "improved": "#28a745",
                        "stable": "#17a2b8",
                        "worsened": "#dc3545",
                        "indeterminate": "#6c757d",
                    },
                )
                fig.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320)
                st.plotly_chart(fig, use_container_width=True)
                if DEMO_MODE:
                    st.caption("⚠️ Based on demo follow-up records.")
            else:
                st.info("No follow-up data yet. Record treatment responses to see trends.")
        except Exception as exc:
            st.warning(f"Could not load treatment trends: {exc}")

    # ── Recent analysis history ─────────────────────────────────────────
    st.subheader("🕒 Recent Analysis History")
    try:
        session = get_session()
        recent = (
            session.query(
                M.PredictionRun.id,
                M.PredictionRun.predicted_class,
                M.PredictionRun.confidence_score,
                M.PredictionRun.model_name,
                M.PredictionRun.is_demo,
                M.PredictionRun.created_at,
                M.Visit.patient_id,
            )
            .join(M.Visit, M.PredictionRun.visit_id == M.Visit.id)
            .order_by(M.PredictionRun.created_at.desc())
            .limit(10)
            .all()
        )
        session.close()
        if recent:
            rows = []
            for r in recent:
                rows.append({
                    "ID": r[0],
                    "Patient": r[6],
                    "Prediction": r[1] or "N/A",
                    "Confidence": f"{(r[2] or 0) * 100:.1f}%",
                    "Model": r[3] or "N/A",
                    "Demo": "✅" if r[4] else "❌",
                    "Date": r[5].strftime("%Y-%m-%d %H:%M") if r[5] else "N/A",
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("No analyses recorded yet. Use **New Skin Analysis** to get started.")
    except Exception as exc:
        st.warning(f"Could not load recent analyses: {exc}")

    # ── Quick actions ───────────────────────────────────────────────────
    st.subheader("⚡ Quick Actions")
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        if st.button("🔬 New Analysis", use_container_width=True):
            st.session_state["_nav_target"] = "New Skin Analysis"
            st.rerun()
    with qa2:
        if st.button("👤 Register Patient", use_container_width=True):
            st.session_state["_nav_target"] = "Patient Management"
            st.rerun()
    with qa3:
        if st.button("📋 Schedule Follow-up", use_container_width=True):
            st.session_state["_nav_target"] = "Treatment Response"
            st.rerun()
    with qa4:
        if st.button("📄 Generate Report", use_container_width=True):
            st.session_state["_nav_target"] = "Reports & Export"
            st.rerun()
