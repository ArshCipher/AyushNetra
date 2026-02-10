"""
End-to-end VoiceEHR Pipeline
Voice → ASR → NER → FHIR → AHMIS/ABDM Integration
"""

import logging
from pathlib import Path
from typing import Dict, Optional, Union

import numpy as np
from pydantic import BaseModel

from .asr import WhisperASR, BhashiniASR, HybridASR, ASRResult
from .fhir import FHIRMapper
from .ner import AyushNER, NERResult

logger = logging.getLogger(__name__)


class EHRRecord(BaseModel):
    """Complete EHR record"""
    patient_id: str
    transcription: ASRResult
    entities: NERResult
    fhir_bundle: Optional[dict] = None
    created_at: str


class VoiceEHRPipeline:
    """
    Complete VoiceEHR pipeline integrating ASR + NER + FHIR
    
    Pipeline stages:
    1. Voice input → ASR (Whisper/Bhashini)
    2. Text → NER (Extract AYUSH entities)
    3. Entities → FHIR R4 mapping
    4. FHIR → AHMIS/ABDM integration
    """
    
    def __init__(
        self,
        asr_model: str = "small",
        ner_model_path: Optional[str] = None,
        use_bhashini: bool = False,
        bhashini_api_key: Optional[str] = None,
        bhashini_user_id: Optional[str] = None,
        practitioner_id: Optional[str] = None,
        organization_id: Optional[str] = None,
        device: str = "auto",
    ):
        """
        Initialize VoiceEHR pipeline
        
        Args:
            asr_model: Whisper model size (small, medium, large-v3)
            ner_model_path: Path to fine-tuned AYUSH NER model
            use_bhashini: Enable Bhashini ASR as fallback
            bhashini_api_key: Bhashini API key
            bhashini_user_id: Bhashini user ID
            practitioner_id: FHIR Practitioner ID
            organization_id: FHIR Organization ID
            device: Compute device (cpu, cuda, auto)
        """
        logger.info("Initializing VoiceEHR pipeline...")
        
        # Initialize ASR
        whisper_asr = WhisperASR(model_size=asr_model, device=device)
        
        if use_bhashini and bhashini_api_key:
            bhashini_asr = BhashiniASR(
                api_key=bhashini_api_key,
                user_id=bhashini_user_id,
            )
            self.asr = HybridASR(whisper_asr, bhashini_asr, prefer_local=True)
        else:
            self.asr = whisper_asr
        
        # Initialize NER
        self.ner = AyushNER(model_path=ner_model_path)
        
        # Initialize FHIR mapper
        self.fhir_mapper = FHIRMapper(
            practitioner_id=practitioner_id,
            organization_id=organization_id,
        )
        
        logger.info("VoiceEHR pipeline ready")
    
    def process_audio(
        self,
        audio_path: Union[str, Path, np.ndarray],
        patient_id: Optional[str] = None,
        language: Optional[str] = None,
        return_fhir: bool = True,
    ) -> EHRRecord:
        """
        Process voice input end-to-end
        
        Args:
            audio_path: Path to audio file or numpy array
            patient_id: Patient identifier
            language: Language code (auto-detect if None)
            return_fhir: Generate FHIR bundle
        
        Returns:
            EHRRecord with transcription, entities, and FHIR bundle
        """
        logger.info(f"Processing audio input for patient: {patient_id}")
        
        # Stage 1: ASR
        logger.info("Stage 1: Running ASR...")
        asr_result = self.asr.transcribe(audio_path, language=language)
        logger.info(f"ASR complete: {len(asr_result.text)} chars, language={asr_result.language}")
        
        # Stage 2: NER
        logger.info("Stage 2: Extracting AYUSH entities...")
        ner_result = self.ner.extract_entities(asr_result.text, language=asr_result.language)
        logger.info(f"NER complete: {len(ner_result.entities)} entities extracted")
        
        # Stage 3: FHIR mapping
        fhir_bundle = None
        if return_fhir and patient_id:
            logger.info("Stage 3: Creating FHIR bundle...")
            structured_entities = self.ner.extract_structured_data(
                asr_result.text,
                language=asr_result.language,
            )
            fhir_bundle = self.fhir_mapper.map_ner_to_fhir(patient_id, structured_entities)
            logger.info(f"FHIR bundle created with {len(fhir_bundle.entry)} resources")
        
        # Create EHR record
        from datetime import datetime
        ehr_record = EHRRecord(
            patient_id=patient_id or "unknown",
            transcription=asr_result,
            entities=ner_result,
            fhir_bundle=fhir_bundle.dict() if fhir_bundle else None,
            created_at=datetime.utcnow().isoformat(),
        )
        
        logger.info("VoiceEHR processing complete")
        return ehr_record
    
    def process_text(
        self,
        text: str,
        patient_id: Optional[str] = None,
        language: str = "hi",
        return_fhir: bool = True,
    ) -> EHRRecord:
        """
        Process text input directly (skip ASR)
        
        Useful for:
        - Manual text entry
        - Editing ASR output
        - Batch processing of existing notes
        
        Args:
            text: Clinical text
            patient_id: Patient identifier
            language: Language code
            return_fhir: Generate FHIR bundle
        
        Returns:
            EHRRecord
        """
        logger.info(f"Processing text input for patient: {patient_id}")
        
        # Create mock ASR result
        asr_result = ASRResult(
            text=text,
            language=language,
            confidence=1.0,
            duration=0.0,
        )
        
        # Extract entities
        ner_result = self.ner.extract_entities(text, language=language)
        logger.info(f"Extracted {len(ner_result.entities)} entities")
        
        # FHIR mapping
        fhir_bundle = None
        if return_fhir and patient_id:
            structured_entities = self.ner.extract_structured_data(text, language=language)
            fhir_bundle = self.fhir_mapper.map_ner_to_fhir(patient_id, structured_entities)
        
        from datetime import datetime
        return EHRRecord(
            patient_id=patient_id or "unknown",
            transcription=asr_result,
            entities=ner_result,
            fhir_bundle=fhir_bundle.dict() if fhir_bundle else None,
            created_at=datetime.utcnow().isoformat(),
        )
    
    def save_to_ahmis(self, ehr_record: EHRRecord, ahmis_api_url: str, api_key: str) -> bool:
        """
        Save EHR record to AHMIS
        
        Args:
            ehr_record: EHR record to save
            ahmis_api_url: AHMIS API endpoint
            api_key: AHMIS API key
        
        Returns:
            True if successful
        """
        import requests
        
        try:
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            
            # Post FHIR bundle to AHMIS
            response = requests.post(
                f"{ahmis_api_url}/fhir",
                json=ehr_record.fhir_bundle,
                headers=headers,
                timeout=30,
            )
            
            response.raise_for_status()
            logger.info(f"EHR saved to AHMIS successfully: {response.status_code}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to save to AHMIS: {e}")
            return False
    
    def save_to_abdm(
        self,
        ehr_record: EHRRecord,
        abha_id: str,
        consent_id: str,
        abdm_gateway_url: str,
    ) -> bool:
        """
        Share EHR record via ABDM (Ayushman Bharat Digital Mission)
        
        Args:
            ehr_record: EHR record
            abha_id: Patient's ABHA ID
            consent_id: ABDM consent artifact ID
            abdm_gateway_url: ABDM Gateway URL
        
        Returns:
            True if successful
        """
        # TODO: Implement full ABDM M3 integration
        # This requires:
        # 1. ABDM authentication
        # 2. Consent verification
        # 3. FHIR bundle transmission
        # 4. Acknowledgment handling
        
        logger.info(f"ABDM integration for ABHA ID: {abha_id}")
        logger.warning("ABDM integration pending implementation (Stage 1 Month 5)")
        return False


if __name__ == "__main__":
    # Example usage
    logging.basicConfig(level=logging.INFO)
    
    # Initialize pipeline
    pipeline = VoiceEHRPipeline(
        asr_model="small",
        device="cpu",
    )
    
    # Example: Process text input (simulating voice)
    text = """
    Rogi 45 varsh, purush, vata-pitta prakriti.
    Mukhy shikayat: kamar dard 3 mahine se, mutra mein jalan.
    Ashmari ka sandeh. Raktachapa 140/90.
    
    Prescribed:
    - Varunadi Kwatha 40ml twice daily with cool water
    - Chandraprabha Vati 2 tablets twice daily
    - Virechana after 3 days of Snehana
    
    Diet: Kulatha soup, coconut water, avoid spinach and tomato.
    Yoga: Pawanmuktasana, Dhanurasana 10 minutes daily.
    """
    
    # Process
    ehr_record = pipeline.process_text(
        text=text,
        patient_id="PAT001",
        language="hi",
    )
    
    # Display results
    print("\n=== VoiceEHR Processing Result ===\n")
    print(f"Patient ID: {ehr_record.patient_id}")
    print(f"Language: {ehr_record.transcription.language}")
    print(f"Text length: {len(ehr_record.transcription.text)} chars")
    print(f"\nEntities extracted: {len(ehr_record.entities.entities)}")
    
    for entity in ehr_record.entities.entities:
        print(f"  {entity.label:12} | {entity.text}")
    
    if ehr_record.fhir_bundle:
        print(f"\nFHIR Bundle: {len(ehr_record.fhir_bundle['entry'])} resources")
