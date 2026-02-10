"""
FHIR R4 Mapping for AYUSH EHR
Converts extracted entities to FHIR-compliant resources
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional
from uuid import uuid4

from fhir.resources.bundle import Bundle, BundleEntry
from fhir.resources.condition import Condition
from fhir.resources.medicationrequest import MedicationRequest
from fhir.resources.observation import Observation
from fhir.resources.patient import Patient
from fhir.resources.procedure import Procedure
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class FHIRMapper:
    """
    Maps AYUSH clinical data to FHIR R4 resources
    """
    
    AYUSH_SYSTEM = "http://ayush.gov.in/fhir/CodeSystem"
    NAMASTE_SYSTEM = "http://ayush.gov.in/namaste"
    
    def __init__(
        self,
        practitioner_id: Optional[str] = None,
        organization_id: Optional[str] = None,
    ):
        """
        Initialize FHIR mapper
        
        Args:
            practitioner_id: FHIR Practitioner resource ID
            organization_id: FHIR Organization resource ID
        """
        self.practitioner_id = practitioner_id or "Practitioner/unknown"
        self.organization_id = organization_id or "Organization/unknown"
        logger.info("FHIR R4 mapper initialized")
    
    def create_patient(
        self,
        abha_id: Optional[str] = None,
        name: Optional[str] = None,
        age: Optional[int] = None,
        gender: Optional[str] = None,
        **kwargs,
    ) -> Patient:
        """
        Create FHIR Patient resource
        
        Args:
            abha_id: ABHA ID (Ayushman Bharat Health Account)
            name: Patient name
            age: Patient age
            gender: Gender (male/female/other)
        
        Returns:
            FHIR Patient resource
        """
        patient = Patient(
            id=str(uuid4()),
            identifier=[
                {
                    "system": "https://healthid.ndhm.gov.in",
                    "value": abha_id or f"temp-{uuid4()}",
                }
            ],
        )
        
        if name:
            patient.name = [{"text": name, "family": name.split()[-1] if " " in name else name}]
        
        if age:
            from datetime import date
            birth_year = date.today().year - age
            patient.birthDate = f"{birth_year}-01-01"
        
        if gender:
            patient.gender = gender.lower()
        
        return patient
    
    def create_condition(
        self,
        patient_id: str,
        disease_name: str,
        disease_code: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> Condition:
        """
        Create FHIR Condition resource for ROGA (disease)
        
        Args:
            patient_id: Patient resource ID
            disease_name: Disease name (e.g., "Ashmari")
            disease_code: AYUSH/NAMASTE disease code
            severity: Severity (mild/moderate/severe)
        
        Returns:
            FHIR Condition resource
        """
        condition = Condition(
            id=str(uuid4()),
            subject={"reference": f"Patient/{patient_id}"},
            code={
                "coding": [
                    {
                        "system": self.AYUSH_SYSTEM,
                        "code": disease_code or disease_name.lower(),
                        "display": disease_name,
                    }
                ],
                "text": disease_name,
            },
            recordedDate=datetime.utcnow().isoformat(),
        )
        
        if severity:
            condition.severity = {
                "coding": [
                    {
                        "system": "http://snomed.info/sct",
                        "code": self._severity_code(severity),
                        "display": severity.capitalize(),
                    }
                ]
            }
        
        return condition
    
    def create_medication_request(
        self,
        patient_id: str,
        medication_name: str,
        dosage: Optional[str] = None,
        frequency: Optional[str] = None,
        duration: Optional[str] = None,
    ) -> MedicationRequest:
        """
        Create FHIR MedicationRequest for DRAVYA (medicine)
        
        Args:
            patient_id: Patient resource ID
            medication_name: Medication name (e.g., "Varunadi Kwatha")
            dosage: Dosage instruction
            frequency: Frequency (e.g., "twice daily")
            duration: Duration (e.g., "30 days")
        
        Returns:
            FHIR MedicationRequest resource
        """
        med_request = MedicationRequest(
            id=str(uuid4()),
            status="active",
            intent="order",
            subject={"reference": f"Patient/{patient_id}"},
            medicationCodeableConcept={
                "coding": [
                    {
                        "system": self.AYUSH_SYSTEM,
                        "code": medication_name.lower().replace(" ", "_"),
                        "display": medication_name,
                    }
                ],
                "text": medication_name,
            },
            authoredOn=datetime.utcnow().isoformat(),
            requester={"reference": self.practitioner_id},
        )
        
        # Add dosage instruction
        if dosage or frequency or duration:
            med_request.dosageInstruction = [
                {
                    "text": f"{dosage or ''} {frequency or ''} for {duration or ''}".strip(),
                    "timing": {
                        "repeat": {
                            "frequency": 2 if "twice" in (frequency or "") else 1,
                            "period": 1,
                            "periodUnit": "d",
                        }
                    },
                }
            ]
        
        return med_request
    
    def create_procedure(
        self,
        patient_id: str,
        procedure_name: str,
        procedure_code: Optional[str] = None,
    ) -> Procedure:
        """
        Create FHIR Procedure resource for KRIYA (Panchakarma)
        
        Args:
            patient_id: Patient resource ID
            procedure_name: Procedure name (e.g., "Virechana")
            procedure_code: AYUSH procedure code
        
        Returns:
            FHIR Procedure resource
        """
        procedure = Procedure(
            id=str(uuid4()),
            status="preparation",  # preparation, in-progress, completed
            subject={"reference": f"Patient/{patient_id}"},
            code={
                "coding": [
                    {
                        "system": self.AYUSH_SYSTEM,
                        "code": procedure_code or procedure_name.lower(),
                        "display": procedure_name,
                    }
                ],
                "text": procedure_name,
            },
            performedDateTime=datetime.utcnow().isoformat(),
            performer=[{"actor": {"reference": self.practitioner_id}}],
        )
        
        return procedure
    
    def create_observation(
        self,
        patient_id: str,
        observation_type: str,
        value: str,
        code: Optional[str] = None,
    ) -> Observation:
        """
        Create FHIR Observation resource for PRAKRITI, vitals, etc.
        
        Args:
            patient_id: Patient resource ID
            observation_type: Type (e.g., "Prakriti", "Blood Pressure")
            value: Observation value
            code: LOINC or AYUSH code
        
        Returns:
            FHIR Observation resource
        """
        observation = Observation(
            id=str(uuid4()),
            status="final",
            subject={"reference": f"Patient/{patient_id}"},
            code={
                "coding": [
                    {
                        "system": self.AYUSH_SYSTEM,
                        "code": code or observation_type.lower().replace(" ", "_"),
                        "display": observation_type,
                    }
                ],
                "text": observation_type,
            },
            valueString=value,
            effectiveDateTime=datetime.utcnow().isoformat(),
        )
        
        return observation
    
    def create_bundle(
        self,
        resources: List,
        bundle_type: str = "transaction",
    ) -> Bundle:
        """
        Create FHIR Bundle containing multiple resources
        
        Args:
            resources: List of FHIR resources
            bundle_type: Bundle type (transaction, collection)
        
        Returns:
            FHIR Bundle resource
        """
        entries = []
        
        for resource in resources:
            entry = BundleEntry(
                fullUrl=f"urn:uuid:{resource.id}",
                resource=resource,
                request={
                    "method": "POST",
                    "url": resource.resource_type,
                } if bundle_type == "transaction" else None,
            )
            entries.append(entry)
        
        bundle = Bundle(
            id=str(uuid4()),
            type=bundle_type,
            entry=entries,
            timestamp=datetime.utcnow().isoformat(),
        )
        
        return bundle
    
    def map_ner_to_fhir(
        self,
        patient_id: str,
        structured_entities: Dict[str, List[str]],
    ) -> Bundle:
        """
        Map NER-extracted entities to FHIR resources
        
        Args:
            patient_id: Patient resource ID
            structured_entities: Dictionary of entity type → list of entities
        
        Returns:
            FHIR Bundle with all resources
        """
        resources = []
        
        # Map ROGA (diseases) to Conditions
        for disease in structured_entities.get("ROGA", []):
            resources.append(self.create_condition(patient_id, disease))
        
        # Map DRAVYA (medicines) to MedicationRequests
        for medicine in structured_entities.get("DRAVYA", []):
            resources.append(self.create_medication_request(patient_id, medicine))
        
        # Map KRIYA (procedures) to Procedures
        for procedure in structured_entities.get("KRIYA", []):
            resources.append(self.create_procedure(patient_id, procedure))
        
        # Map PRAKRITI to Observations
        for prakriti in structured_entities.get("PRAKRITI", []):
            resources.append(
                self.create_observation(patient_id, "Prakriti", prakriti)
            )
        
        # Create bundle
        return self.create_bundle(resources)
    
    def _severity_code(self, severity: str) -> str:
        """Map severity to SNOMED CT code"""
        mapping = {
            "mild": "255604002",
            "moderate": "6736007",
            "severe": "24484000",
        }
        return mapping.get(severity.lower(), "255604002")
    
    def to_json(self, resource) -> str:
        """Convert FHIR resource to JSON"""
        return resource.json(indent=2)
    
    def to_dict(self, resource) -> dict:
        """Convert FHIR resource to dictionary"""
        return resource.dict()


if __name__ == "__main__":
    # Example usage
    logging.basicConfig(level=logging.INFO)
    
    # Initialize mapper
    mapper = FHIRMapper(
        practitioner_id="Practitioner/dr-sharma",
        organization_id="Organization/ayush-hospital-delhi",
    )
    
    # Create patient
    patient = mapper.create_patient(
        abha_id="12-3456-7890-1234",
        name="राम कुमार",
        age=45,
        gender="male",
    )
    
    # Sample NER entities
    structured_entities = {
        "ROGA": ["Ashmari", "Raktachapa"],
        "DRAVYA": ["Varunadi Kwatha", "Chandraprabha Vati"],
        "KRIYA": ["Virechana"],
        "PRAKRITI": ["Vata-Pitta"],
    }
    
    # Map to FHIR
    bundle = mapper.map_ner_to_fhir(patient.id, structured_entities)
    
    print("\nFHIR Bundle created:")
    print(f"  Type: {bundle.type}")
    print(f"  Entries: {len(bundle.entry)}")
    
    # Print JSON
    print("\nBundle JSON (first 500 chars):")
    print(mapper.to_json(bundle)[:500] + "...")
