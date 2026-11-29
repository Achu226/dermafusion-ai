"""Follow-up service for treatment response tracking."""
import logging
from datetime import datetime
from src.database.db import get_session
from src.database import models as M

logger = logging.getLogger(__name__)


class FollowupService:
    """Service handling follow-up visits and treatment response tracking."""

    @staticmethod
    def create_followup(patient_id: int, visit_id: int, data: dict) -> dict:
        session = get_session()
        try:
            # Calculate prototype heuristic response score
            symptom_change = data.get("symptom_change_score", 0.5)
            clinician_score = data.get("clinician_score", 0.7)
            response_score = round((symptom_change * 0.4) + (clinician_score * 0.6), 2)

            if response_score > 0.7:
                category = "improved"
            elif response_score > 0.4:
                category = "stable"
            else:
                category = "worsened"

            followup = M.FollowUpObservation(
                visit_id=visit_id,
                patient_id=patient_id,
                observation_date=datetime.utcnow(),
                symptoms_text=data.get("symptoms_text", ""),
                lesion_size_mm=data.get("lesion_size_mm"),
                response_category=category,
                response_score=response_score,
                score_formula="Prototype heuristic: (0.4 * symptom_change) + (0.6 * clinician_score)",
                clinician_assessment=data.get("clinician_assessment", "Pending review"),
                notes=data.get("notes", "")
            )
            session.add(followup)
            session.commit()
            return {"success": True, "followup_id": followup.id, "category": category, "score": response_score}
        except Exception as e:
            session.rollback()
            logger.error(f"Error creating followup: {e}")
            return {"success": False, "error": str(e)}
        finally:
            session.close()

    @staticmethod
    def get_followups(patient_id: int):
        session = get_session()
        try:
            return session.query(M.FollowUpObservation).filter_by(patient_id=patient_id).all()
        finally:
            session.close()
