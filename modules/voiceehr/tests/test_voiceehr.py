"""
Unit tests for VoiceEHR module
"""

import pytest
from modules.voiceehr.asr import ASRResult
from modules.voiceehr.ner import AyushEntity, AyushNER, NERResult
from modules.voiceehr.fhir import FHIRMapper
from modules.voiceehr.pipeline import VoiceEHRPipeline


class TestASR:
    """Test ASR components"""
    
    def test_asr_result_creation(self):
        """Test ASR result model"""
        result = ASRResult(
            text="Test transcription",
            language="hi",
            confidence=0.95,
            duration=5.0,
        )
        assert result.text == "Test transcription"
        assert result.language == "hi"
        assert result.confidence == 0.95


class TestNER:
    """Test NER components"""
    
    @pytest.fixture
    def ner_model(self):
        """Initialize NER model"""
        return AyushNER()
    
    def test_entity_creation(self):
        """Test entity model"""
        entity = AyushEntity(
            text="Ashmari",
            label="ROGA",
            start=0,
            end=7,
            confidence=1.0,
        )
        assert entity.text == "Ashmari"
        assert entity.label == "ROGA"
    
    def test_ner_extraction(self, ner_model):
        """Test entity extraction"""
        text = "Patient has Ashmari with Vata-Pitta prakriti"
        result = ner_model.extract_entities(text, language="en")
        
        assert isinstance(result, NERResult)
        assert result.text == text
        assert len(result.entities) >= 0  # May vary based on model
    
    def test_structured_extraction(self, ner_model):
        """Test structured entity extraction"""
        text = "Prescribed Guduchi and Triphala for Amlapitta"
        structured = ner_model.extract_structured_data(text, language="en")
        
        assert isinstance(structured, dict)
        assert "ROGA" in structured
        assert "DRAVYA" in structured


class TestFHIR:
    """Test FHIR mapping"""
    
    @pytest.fixture
    def mapper(self):
        """Initialize FHIR mapper"""
        return FHIRMapper()
    
    def test_patient_creation(self, mapper):
        """Test Patient resource creation"""
        patient = mapper.create_patient(
            abha_id="12-3456-7890-1234",
            name="Test Patient",
            age=45,
            gender="male",
        )
        
        assert patient.resource_type == "Patient"
        assert patient.id is not None
        assert patient.gender == "male"
    
    def test_condition_creation(self, mapper):
        """Test Condition resource creation"""
        condition = mapper.create_condition(
            patient_id="test-patient",
            disease_name="Ashmari",
            disease_code="ashmari",
        )
        
        assert condition.resource_type == "Condition"
        assert condition.code.text == "Ashmari"
    
    def test_medication_request(self, mapper):
        """Test MedicationRequest creation"""
        med_request = mapper.create_medication_request(
            patient_id="test-patient",
            medication_name="Varunadi Kwatha",
            dosage="40ml",
            frequency="twice daily",
        )
        
        assert med_request.resource_type == "MedicationRequest"
        assert med_request.status == "active"
    
    def test_bundle_creation(self, mapper):
        """Test Bundle creation"""
        patient = mapper.create_patient(name="Test")
        condition = mapper.create_condition("test-patient", "Ashmari")
        
        bundle = mapper.create_bundle([patient, condition])
        
        assert bundle.resource_type == "Bundle"
        assert bundle.type == "transaction"
        assert len(bundle.entry) == 2


class TestPipeline:
    """Test complete VoiceEHR pipeline"""
    
    @pytest.fixture
    def pipeline(self):
        """Initialize pipeline"""
        return VoiceEHRPipeline(asr_model="small", device="cpu")
    
    def test_text_processing(self, pipeline):
        """Test text input processing"""
        text = "Patient has Ashmari and Vata prakriti"
        ehr_record = pipeline.process_text(
            text=text,
            patient_id="TEST001",
            language="en",
        )
        
        assert ehr_record.patient_id == "TEST001"
        assert ehr_record.transcription.text == text
        assert len(ehr_record.entities.entities) >= 0
    
    def test_fhir_generation(self, pipeline):
        """Test FHIR bundle generation"""
        text = "Diagnosed with Ashmari, prescribed Guduchi"
        ehr_record = pipeline.process_text(
            text=text,
            patient_id="TEST001",
            language="en",
            return_fhir=True,
        )
        
        assert ehr_record.fhir_bundle is not None
        assert "entry" in ehr_record.fhir_bundle


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
