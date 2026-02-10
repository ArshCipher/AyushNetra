"""
VoiceEHR API Router
Endpoints for voice-based EHR creation
"""

from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from modules.voiceehr import VoiceEHRPipeline

router = APIRouter()

# Initialize pipeline (in production, use dependency injection)
pipeline = VoiceEHRPipeline(asr_model="small", device="cpu")


class TextEHRRequest(BaseModel):
    text: str
    patient_id: str
    language: str = "hi"
    return_fhir: bool = True


class EHRResponse(BaseModel):
    patient_id: str
    transcription: str
    language: str
    entities: list
    fhir_bundle: Optional[dict] = None
    created_at: str


@router.post("/process-voice", response_model=EHRResponse)
async def process_voice(
    audio: UploadFile = File(...),
    patient_id: str = "unknown",
    language: Optional[str] = None,
):
    """
    Process voice input to create EHR
    
    Args:
        audio: Audio file (wav, mp3, etc.)
        patient_id: Patient identifier
        language: Language code (auto-detect if None)
    
    Returns:
        EHR record with entities and FHIR bundle
    """
    try:
        # Save uploaded file temporarily
        import tempfile
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp.write(await audio.read())
            tmp_path = tmp.name
        
        # Process audio
        ehr_record = pipeline.process_audio(
            audio_path=tmp_path,
            patient_id=patient_id,
            language=language,
        )
        
        # Clean up
        import os
        os.unlink(tmp_path)
        
        # Format response
        return EHRResponse(
            patient_id=ehr_record.patient_id,
            transcription=ehr_record.transcription.text,
            language=ehr_record.transcription.language,
            entities=[e.dict() for e in ehr_record.entities.entities],
            fhir_bundle=ehr_record.fhir_bundle,
            created_at=ehr_record.created_at,
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@router.post("/process-text", response_model=EHRResponse)
async def process_text(request: TextEHRRequest):
    """
    Process text input to create EHR
    
    Args:
        request: Text EHR request
    
    Returns:
        EHR record with entities and FHIR bundle
    """
    try:
        ehr_record = pipeline.process_text(
            text=request.text,
            patient_id=request.patient_id,
            language=request.language,
            return_fhir=request.return_fhir,
        )
        
        return EHRResponse(
            patient_id=ehr_record.patient_id,
            transcription=ehr_record.transcription.text,
            language=ehr_record.transcription.language,
            entities=[e.dict() for e in ehr_record.entities.entities],
            fhir_bundle=ehr_record.fhir_bundle,
            created_at=ehr_record.created_at,
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@router.get("/languages")
async def get_supported_languages():
    """Get list of supported languages"""
    return {
        "languages": [
            {"code": "hi", "name": "Hindi"},
            {"code": "en", "name": "English"},
            {"code": "ta", "name": "Tamil"},
            {"code": "te", "name": "Telugu"},
            {"code": "kn", "name": "Kannada"},
            {"code": "ml", "name": "Malayalam"},
            {"code": "bn", "name": "Bengali"},
            {"code": "mr", "name": "Marathi"},
            {"code": "gu", "name": "Gujarati"},
            {"code": "or", "name": "Odia"},
        ]
    }
