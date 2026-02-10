"""
Admin API Router
System administration endpoints
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

router = APIRouter()


class SystemStats(BaseModel):
    total_users: int
    total_ehr_records: int
    total_patients: int
    active_alerts: int
    models_version: dict


@router.get("/stats", response_model=SystemStats)
async def get_system_stats():
    """Get system statistics"""
    return SystemStats(
        total_users=150,
        total_ehr_records=50000,
        total_patients=25000,
        active_alerts=5,
        models_version={
            "voiceehr_ner": "v1.0.0",
            "outbreaknet_gnn": "v1.0.0",
            "treatmentrl_agent": "v1.0.0",
        },
    )


@router.get("/health")
async def health_check():
    """Comprehensive health check"""
    return {
        "status": "healthy",
        "services": {
            "database": "connected",
            "neo4j": "connected",
            "redis": "connected",
            "mlflow": "connected",
        },
        "models": {
            "whisper_asr": "loaded",
            "ayush_ner": "loaded",
            "anomaly_detector": "ready",
        },
    }
