"""Patient service layer for business logic."""
import logging
from src.database.db import get_session
from src.database.repositories import PatientRepository, AuditRepository

logger = logging.getLogger(__name__)


class PatientService:
    """Service handling patient business logic."""

    @staticmethod
    def create_patient(data: dict) -> dict:
        session = get_session()
        try:
            patient = PatientRepository.create(session, data)
            AuditRepository.log(
                session,
                event_type="CREATE",
                entity_type="Patient",
                entity_id=patient.id,
                user_identifier="system",
                details={"patient_id": patient.patient_id, "name": patient.name}
            )
            session.commit()
            return {"success": True, "patient": patient}
        except Exception as e:
            session.rollback()
            logger.error(f"Error creating patient: {e}")
            return {"success": False, "error": str(e)}
        finally:
            session.close()

    @staticmethod
    def get_patient(patient_id: int):
        session = get_session()
        try:
            return PatientRepository.get_by_id(session, patient_id)
        finally:
            session.close()

    @staticmethod
    def search_patients(query: str):
        session = get_session()
        try:
            return PatientRepository.search(session, query)
        finally:
            session.close()

    @staticmethod
    def list_patients():
        session = get_session()
        try:
            return PatientRepository.list_all(session)
        finally:
            session.close()
