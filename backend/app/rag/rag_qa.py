from app.services.intelligence_service import IntelligenceService


def rag_qa(query: str) -> dict:
    service = IntelligenceService()
    return service.answer(query)
